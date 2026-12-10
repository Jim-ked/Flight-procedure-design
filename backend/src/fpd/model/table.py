"""Project tables: one schema and one set of geographic records per imported table."""

import math
import re
import struct
from typing import Literal

from pydantic import Field, StrictFloat, StrictInt, StrictStr, model_validator

from fpd.model.base import Entity, Model

Category = Literal["fixes", "obstacles", "navaids", "runways"]
Datum = Literal["WGS84", "CGCS2000", "Beijing1954"]
Cell = StrictStr | StrictInt | StrictFloat | None


class TableError(ValueError):
    pass


class TableField(Model):
    name: str = Field(pattern=r"^[\p{L}][\p{L}\p{N}_]*$")
    alias: str = Field(min_length=1)
    type: Literal["text", "int32", "float32", "float64"]
    nullable: bool = True
    max_length: int | None = Field(default=None, ge=1)
    unit: str = ""
    decimals: int | None = Field(default=None, ge=0, le=15)

    def parse(self, value: Cell) -> Cell:
        if value is None or value == "":
            if not self.nullable:
                raise TableError("不能为空")
            return None
        if self.type == "text":
            if not isinstance(value, str):
                raise TableError("需要文本")
            if self.max_length is not None and len(value) > self.max_length:
                raise TableError(f"最多 {self.max_length} 个字符")
            return value
        if self.type == "int32":
            if isinstance(value, str):
                if not re.fullmatch(r"[+-]?\d+", value.strip()):
                    raise TableError("需要整型，不能截断小数")
                value = int(value)
            if not isinstance(value, int) or not -(2**31) <= value < 2**31:
                raise TableError("需要 32 位整型")
            return value
        try:
            number = float(value)
            if self.type == "float32":
                number = struct.unpack("f", struct.pack("f", number))[0]
        except (ValueError, OverflowError) as error:
            raise TableError("数值格式或范围无效") from error
        if not math.isfinite(number):
            raise TableError("需要有限数值")
        return number


def text_field(name: str, alias: str, nullable: bool = False) -> TableField:
    return TableField(name=name, alias=alias, type="text", nullable=nullable)


def number_field(name: str, alias: str, unit: str = "m", nullable: bool = True) -> TableField:
    return TableField(name=name, alias=alias, type="float64", nullable=nullable,
                      unit=unit, decimals=8 if unit == "°" else 2)


def standard_fields(category: Category) -> list[TableField]:
    identity = [text_field("external_id", "外部编号")]
    position = [number_field("longitude_deg", "经度", "°", False),
                number_field("latitude_deg", "纬度", "°", False)]
    if category == "fixes":
        return identity + [text_field("name", "点名")] + position
    if category == "obstacles":
        return identity + [text_field("name", "名称")] + position + [
            number_field("top_elevation_m", "顶标高", nullable=False),
            number_field("ground_elevation_m", "地面标高"),
            number_field("own_height_m", "自身高度")]
    if category == "navaids":
        return identity + [text_field("name", "名称"), text_field("ident", "识别码", True),
                           text_field("facility_type", "设施类型")] + position + [
            number_field("frequency", "频率", ""), text_field("frequency_unit", "频率单位", True),
            text_field("channel", "波道", True), number_field("antenna_elevation_m", "天线标高")]
    return identity + [text_field("runway", "跑道编号"), text_field("direction", "方向标识"),
                       text_field("position_id", "位置编号"), text_field("role", "位置角色")] + position + [
        number_field("elevation_m", "标高"), number_field("length_m", "跑道长度", nullable=False),
        number_field("width_m", "跑道宽度", nullable=False),
        number_field("true_bearing_deg", "真方位", "°"), number_field("magnetic_bearing_deg", "磁方位", "°")]


class TableRecord(Entity):
    values: dict[str, Cell]


class ProjectTable(Entity):
    name: str = Field(min_length=1)
    category: Category
    fields: list[TableField]
    records: list[TableRecord] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_table(self) -> "ProjectTable":
        fields = {field.name: field for field in self.fields}
        if len(fields) != len(self.fields):
            raise TableError("字段名称不能重复")
        for standard in standard_fields(self.category):
            field = fields.get(standard.name)
            if field is None or (field.type, field.nullable, field.unit) != (
                    standard.type, standard.nullable, standard.unit):
                raise TableError(f"必需字段 {standard.name} 的类型、空值规则及单位不能改变")
        ids, external_ids = set(), set()
        for index, record in enumerate(self.records, 1):
            if record.id in ids:
                raise TableError(f"第 {index} 行：记录 ID 重复")
            ids.add(record.id)
            if set(record.values) != set(fields):
                raise TableError(f"第 {index} 行：记录字段与表字段不一致")
            for name, field in fields.items():
                try:
                    record.values[name] = field.parse(record.values[name])
                except TableError as error:
                    raise TableError(f"第 {index} 行 / {field.alias} ({name})：{error}") from error
            values = record.values
            external_id = values["external_id"]
            if external_id in external_ids:
                raise TableError(f"第 {index} 行 / 外部编号：{external_id} 重复")
            external_ids.add(external_id)
            for name, limit in (("longitude_deg", 180), ("latitude_deg", 90)):
                if not -limit <= values[name] <= limit:
                    raise TableError(f"第 {index} 行 / {fields[name].alias}：超出 ±{limit}°")
            if self.category == "navaids" and ((values["frequency"] is None) != (values["frequency_unit"] is None)):
                raise TableError(f"第 {index} 行：频率与频率单位须一同填写")
        if self.category == "runways":
            self.validate_runway_rows()
        return self

    def validate_runway_rows(self) -> None:
        positions, dimensions, bearings, roles = {}, {}, {}, set()
        for index, record in enumerate(self.records, 1):
            v = record.values
            if v["role"] not in ("threshold", "physical_end", "der"):
                raise TableError(f"第 {index} 行 / 位置角色：使用 threshold、physical_end 或 der")
            role = (v["runway"], v["direction"], v["role"])
            if role in roles:
                raise TableError(f"第 {index} 行：同一方向的位置角色重复")
            roles.add(role)
            location = (v["longitude_deg"], v["latitude_deg"], v["elevation_m"])
            key = (v["runway"], v["position_id"])
            if key in positions and positions[key] != location:
                raise TableError(f"第 {index} 行：相同位置编号的坐标或标高不一致")
            positions[key] = location
            size = (v["length_m"], v["width_m"])
            if min(size) <= 0 or (v["runway"] in dimensions and dimensions[v["runway"]] != size):
                raise TableError(f"第 {index} 行：跑道尺寸必须为正且同一跑道一致")
            dimensions[v["runway"]] = size
            bearing = (v["true_bearing_deg"], v["magnetic_bearing_deg"])
            direction = (v["runway"], v["direction"])
            if any(angle is not None and not 0 <= angle < 360 for angle in bearing):
                raise TableError(f"第 {index} 行：跑道方位须在 [0, 360) 度范围内")
            if direction in bearings and bearings[direction] != bearing:
                raise TableError(f"第 {index} 行：同一跑道方向的方位不一致")
            bearings[direction] = bearing
