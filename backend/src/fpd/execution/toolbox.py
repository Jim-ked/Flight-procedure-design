"""Task directory, separate from algorithms and Vue panel implementations."""

from fpd.model.base import MissingObject
from fpd.model.toolbox import Tool, ToolAction, ToolGroup

COORDINATES = Tool(
    id="coordinates",
    label="坐标转换",
    responsibility="calculation",
    status="ready",
    actions=[
        ToolAction(
            method_id=method,
            label=label,
            output="coordinates",
            operations={"calculate": method},
            position_inputs=slots,
        )
        for method, label, slots in [
            ("coordinates.projection_forward", "经纬度到项目 XY", ["position"]),
            ("coordinates.projection_inverse", "项目 XY 到经纬度", []),
            ("coordinates.geodesic_direct", "真方位与距离求位置", ["origin"]),
            ("coordinates.geodesic_inverse", "两点求真方位与距离", ["start", "end"]),
        ]
    ],
)
WIND_SPIRAL = Tool(
    id="wind_spiral",
    label="风螺旋",
    responsibility="design",
    status="partial",
    actions=[
        ToolAction(
            method_id="performance.tas",
            label="真空速",
            output="values",
            operations={"calculate": "performance.tas"},
        ),
        ToolAction(
            method_id="performance.turn",
            label="转弯性能",
            output="values",
            operations={"calculate": "performance.turn"},
        ),
        ToolAction(
            method_id="turn.nominal",
            label="局部标称航迹",
            output="nominal_track",
            position_inputs=["start", "turn_point", "end.exit_point"],
            operations={
                name: f"turn.nominal.{name}" for name in ("preview", "create", "update", "remove")
            },
        ),
        ToolAction(
            method_id="wind_spiral.single",
            label="单风螺旋",
            output="construction",
            position_inputs=["start", "direction_point"],
            operations={
                name: f"wind_spiral.single.{name}"
                for name in ("preview", "create", "update", "remove")
            },
        ),
    ],
)

GROUPS = [
    ToolGroup(
        id="general",
        label="通用计算与构造",
        tools=[
            COORDINATES,
            Tool(
                id="key_positions", label="关键位置计算", responsibility="calculation",
                status="partial",
                actions=[ToolAction(
                    method_id="position.departure_tp", label="常规离场 TP", output="coordinates",
                    operations={name: f"position.departure_tp.{name}"
                                for name in ("preview", "create", "update")},
                    position_inputs=["der"],
                )],
            ),
            Tool(
                id="navaid_tolerance", label="导航设施定位容差", responsibility="design",
                status="partial",
                actions=[ToolAction(
                    method_id="tolerance.vor_angular", label="VOR 单台角容差",
                    output="construction", position_inputs=["station", "target"],
                    operations={name: f"tolerance.vor_angular.{name}"
                                for name in ("preview", "create", "update", "remove")},
                ), ToolAction(
                    method_id="tolerance.dme_distance", label="DME 距离容差",
                    output="values", position_inputs=["station"],
                    operations={"calculate": "tolerance.dme_distance.calculate"},
                ), ToolAction(
                    method_id="tolerance.dme_slant_correction", label="DME 斜距改正",
                    output="values", position_inputs=["station"],
                    operations={"calculate": "tolerance.dme_slant_correction.calculate"},
                ), ToolAction(
                    method_id="tolerance.vor_dme_homing_fix", label="向台 VOR/DME 定位容差",
                    output="construction", position_inputs=["station"],
                    operations={"preview": "tolerance.vor_dme_homing_fix.preview"},
                )],
            ),
            Tool(id="pbn_tolerance", label="PBN 定位容差", responsibility="calculation"),
            WIND_SPIRAL,
        ],
    ),
    ToolGroup(
        id="conventional",
        label="常规导航及传统程序方法",
        tools=[
            Tool(id=key, label=label, responsibility="design")
            for key, label in [
                ("conventional_departure", "常规离场"),
                ("conventional_arrival", "常规进场"),
                ("non_precision_approach", "非精密进近"),
                ("conventional_holding", "传统等待模板"),
                ("dme_arc", "DME 弧"),
                ("precision_approach", "精密进近"),
                ("circling", "盘旋进近"),
            ]
        ],
    ),
    ToolGroup(
        id="pbn",
        label="PBN 专用方法",
        tools=[
            Tool(id=key, label=label, responsibility="design")
            for key, label in [
                ("pbn_straight", "PBN 直线"),
                ("fly_by", "旁切转弯"),
                ("fly_over_df", "飞越与 DF 转弯"),
                ("rf_leg", "RF 航段"),
                ("pbn_departure", "PBN 离场"),
                ("pbn_arrival", "PBN 进场"),
                ("rnp_approach", "RNP 进近"),
                ("rnav_holding", "RNAV 等待"),
            ]
        ],
    ),
    ToolGroup(
        id="assessment",
        label="独立障碍评价与区域高度",
        tools=[
            Tool(id=key, label=label, responsibility="assessment")
            for key, label in [
                ("primary_secondary", "主副区障碍评价"),
                ("turn_area", "转弯区障碍评价"),
                ("msa_taa", "MSA / TAA"),
            ]
        ],
    ),
    ToolGroup(
        id="drawing",
        label="图面辅助",
        tools=[
            Tool(id="symbols", label="图符与注记", responsibility="display"),
            *[
                Tool(id=key, label=label, responsibility="construction")
                for key, label in [
                    ("distance_circle", "距离圆"),
                    ("runway_extension", "跑道延长线"),
                    ("width_frame", "定宽框"),
                    ("expansion_lines", "扩张角线"),
                    ("angle_arc", "指定角圆弧"),
                ]
            ],
        ],
    ),
]


def get_tool(tool_id: str) -> Tool:
    for group in GROUPS:
        for tool in group.tools:
            if tool.id == tool_id:
                return tool
    raise MissingObject(f"工具不存在：{tool_id}")
