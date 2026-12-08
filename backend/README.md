# 数据与路径后端

当前实现读取已整理 ZWTN 数据、保存和重开工程、向现有路径加入基础点引用或高度事件、重排及删除一次出现。对应的[Vue 工作区](../frontend/README.md)已接入。基础数据暂为只读；程序新建、数据修改、坐标重算和专业算法随后按需要实现。

采用 Python 3.12、Pydantic 数据模型和 FastAPI 接口。一个进程持有一个工程，按操作直接调用函数。没有兼容旧文件的迁移器、通用仓储、任务队列、插件注册或异常兜底。载入文件时 ID 必须已经存在，只有新建对象时分配 ID。

## 安装和运行

在 `backend/` 中执行，依赖只安装到本项目虚拟环境：

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.lock.txt
.venv/Scripts/python -m pip install --no-build-isolation --no-deps -e .
```

`requirements-dev.lock.txt` 记录当前 Windows/Python 3.12 开发环境的实际依赖版本。运行依赖和开发检查依赖分别声明在 `pyproject.toml`；测试客户端使用当前 Starlette 所需的 [HTTPX2](https://starlette.dev/testclient/)。

将已整理数据导入独立工程文件，目标文件夹需已存在：

```powershell
.venv/Scripts/python -m fpd import-zwtn '完整路径/ZWTN基础数据.json' '完整路径/zwtn.fpd.json'
.venv/Scripts/python -m fpd serve '完整路径/zwtn.fpd.json' --port 8000
```

服务只监听本机 `127.0.0.1`。启动后在 `http://127.0.0.1:8000/docs` 调试接口；终端 Ctrl+C 停止。本阶段使用单进程，不启用多 worker。接口处理短小的本机读写和路径操作，尚未加入耗时计算。

`import-zwtn` 只接受已整理数据的确定结构，不读取原始 PDF，不猜字段、不补默认坐标。它保留原始公布值和推导记录，直接采用既有坐标；跑道位置按已确认的 ZWTN 端点关系归并。导入结果包含三条进近过渡路径与一条按已有指令表达的复飞路径，没有计算其航迹或保护区。

## 已有接口

| 操作 | 路由 |
| --- | --- |
| 读取当前工程及四类数据 | `GET /api/project` |
| 取得基础数据的米制展示几何 | `GET /api/map` |
| 打开、保存或另存 | `POST /api/project/open`、`POST /api/project/save` |
| 查看路径及其使用的点定义 | `GET /api/procedures/{procedure_id}/paths/{path_id}` |
| 查看相邻出现组成的航段引用 | 上述路径下 `GET /segments` |
| 添加点或高度事件 | 上述路径下 `POST /occurrences` |
| 重排 | `PATCH /api/procedures/{procedure_id}/paths/{path_id}` |
| 删除一次出现 | 上述路径下 `DELETE /occurrences/{occurrence_id}` |

加点请求示例：

```json
{
  "position_ref": {"kind": "fix", "id": "TN802"},
  "use": {"role": "FAF"},
  "after_occurrence_id": null
}
```

`after_occurrence_id` 为空时追加到末尾；指定 ID 时插在该次出现后。高度事件请求使用 `event` 字段，例如 `{"event":{"kind":"altitude_event","altitude_m":1700}}`。重排提交 `{"occurrence_ids":["出现ID1","出现ID2"]}`，必须恰好列出当前每次出现。

编辑返回完整的小规模路径及其使用的 PointUse，前端可直接替换该路径。相同位置与用途/条件复用 PointUse，每次出现始终有独立 ID。删除一次出现保留基础记录和程序使用定义。未计算的高度事件只有条件，没有坐标。

保存请求 `{}` 写入当前文件，`{"path":"完整目标路径"}` 另存；打开同样提交 path。保存先写临时文件，完成后替换目标。字段错误和无效重排返回 422，引用不存在返回 404，使用 FastAPI 的 `detail` 响应；其他错误直接抛出供开发定位，不伪装成成功。

## 代码入口

| 文件或目录 | 内容 |
| --- | --- |
| `model/` | 当前实际使用的数据与程序类型 |
| `projects/zwtn.py` | 已整理数据到当前模型的明确字段映射 |
| `projects/storage.py` | 工程 JSON 读写 |
| `projects/references.py` | 基础位置与跑道角色引用解析 |
| `procedures/paths.py` | 点出现、复用、重排与删除 |
| `execution/workspace.py` | 一个工程的操作入口 |
| `api/`、`app.py` | 请求类型、路由和服务组装 |
| `spatial/local_frame.py` | ARP 局部展示坐标转换 |
| `execution/map_scene.py` | 基础点、跑道轮廓与记录身份的图面装配 |
| `tests/` | 独立的小型算例和 12 项行为检查 |

当前 Project 只保存已经实现的字段，不给设计对象、图层和计算结果建立空实现。[总体规格](../docs/software/data-contracts.md)描述后续接口范围；当前可调用内容以本页及生成的 OpenAPI 为准。

## 图面与坐标

`GET /api/map` 返回一个 `MapScene`：`frame` 明确投影定义与米单位；`arp`、`obstacles`、`fixes`、`navaids` 返回 `id + label + xy`；`runways` 返回 `id + label + ring`。响应内所有几何共用该 frame，ID 对应原始基础记录。它是本机展示接口，不作为经纬度 GeoJSON 导出。

本轮采用 ARP 为中心的椭球方位等距投影（AEQD）。pyproj 使用 `always_xy=True`，输入经度、纬度，输出东、北坐标，未改写源位置。WGS84 是本次 ZWTN 开发展示的明确假定，资料中的原始大地基准仍保持未确认。跑道轮廓使用已保存物理端位置及宽度；像素描边只是显示样式。[pyproj 轴序](https://pyproj4.github.io/pyproj/stable/api/transformer.html)、[PROJ AEQD](https://proj.org/en/stable/operations/projections/aeqd.html)

本机 ZWTN 的 163 个原始位置核对结果：最远约 396.76 km；采样位置的最大局部尺度偏差约 646.42 ppm（0.646 m/km）；正反算最大数值差约 2.14×10⁻¹⁴ 度。正反算数值差不代表源资料精度，也不表示两点间平面距离没有投影变形。因此该框架当前用于展示；专业计算接入时另按方法范围确定计算框架与距离含义，不直接将展示距离作为大地距离。

图面请求不会创建工程对象或修改文件；缩放、平移、选择、显隐和标注均由前端处理，不重复请求展示几何。程序路径没有连线冒充标称航迹，高度事件仍无计算位置。

## 检查

```powershell
.venv/Scripts/python -m ruff check src tests
.venv/Scripts/python -m pytest -q
```

测试覆盖重复点、角色不同的使用、事件/重排/删除、保存重开、替换失败保留旧文件和 HTTP 操作。测试不依赖本机 ZWTN 文件。真实 ZWTN 数据另在本机做接入、引用和保存重开核对，不上传到公开仓库；这些检查不涉及 CAD。
