# 数据、程序与工具后端

当前实现 ZWTN 数据接入、工程读写、航图与程序管理、点序引用编辑、基础数据展示几何，局部标称转弯与单风螺旋，以及风标恢复模型的真空速和转弯性能标量计算。对应的[Vue 工作区](../frontend/README.md)已接入。基础数据暂为只读；共用航段、完整程序航迹与保护区方法随后按需要实现。

一个项目组织一个机场的多张航图，每张航图组织多个程序。`Project.charts` 保存航图名称和可选图号，`Procedure.chart_id` 表达归属。名称由用户填写，不从机场、跑道或程序类型生成。旧范例缺少航图归属时保持 null，由用户归入航图，不把旧点序自动升级为多个程序。

| 编辑 | 接口 |
| --- | --- |
| 项目重命名 | `PATCH /api/project`，`{name}` |
| 添加航图 | `POST /api/charts`，`{name, number?}` |
| 航图改名及图号编辑 | `PATCH /api/charts/{id}`，`{name, number?}` |
| 添加程序 | `POST /api/charts/{id}/procedures`，`{name, kind}` |
| 程序重命名 | `PATCH /api/procedures/{id}`，`{name}` |
| 程序归入航图 | `PUT /api/procedures/{id}/chart`，`{chart_id}` |
| 删除航图或程序 | `DELETE /api/charts/{id}`、`DELETE /api/procedures/{id}` |

删除程序同时移除其用点、旧点序、所属构造和图面设置；删除航图包含其程序。基础数据和工程构造保留。当前尚无共用航段对象，不能将此删除范围直接套用到后续共用航段。编辑先更新内存工程，由保存接口落盘。

程序用点的角色、通过方式、报告要求、注记与约束可通过 `PUT /api/procedures/{procedure_id}/point-uses/{point_use_id}` 修改。`PointUseProperties` 是新增引用和修改用点共用的业务输入；基础位置与路径出现 ID 不变。响应包含更新用点与程序展示点，passing、reporting、annotation 随展示载荷传给前端。未指定的属性保留空值，不从坐标整理记录推断。

程序用点还可引用标称转弯出口：`{"kind":"result","object_id":"…","part_key":"turn_exit"}`。在路径添加请求的 `position_ref` 中提交即可；来源限于工程构造或当前程序的构造，点位从已存解析结果及其框架取得。转弯更新返回 `procedure_points`，Vue 同时更新相关程序图面。工具的 `PositionRef` 仍只接基础位置，不接结果点。

`DELETE /api/procedures/{procedure_id}/point-uses/{point_use_id}` 删除没有路径引用的用点，成功返回 204。用点仍被路径引用、或转弯仍被程序用点引用时返回 409，并说明实际引用范围；先从路径移除引用、再删除用点，即可解除与来源构造的关系。保存工程同时保存这些引用，不复制结果坐标。

采用 Python 3.12、Pydantic 数据模型和 FastAPI 接口。一个进程持有一个工程，按操作直接调用函数。没有兼容旧文件的迁移器、通用仓储、任务队列、插件注册或异常兜底。载入文件时 ID 必须已经存在，只有新建对象时分配 ID。

## 项目文件

服务可用 `python -m fpd serve --port 8000` 空启动，或保留启动参数打开已有文件。没有活动项目时 `GET /api/project` 返回 null；需要项目的业务接口返回 409。Vue 提供新建、打开、保存和另存为。

| 操作 | 接口与行为 |
| --- | --- |
| 新建 | `POST /api/project/new`，输入 `name`、`airport_name`、`icao`、ARP 的 `latitude_deg`/`longitude_deg`；返回 project 和 scene |
| 从浏览器打开 | `POST /api/project/load`，请求为完整 Project；验证并生成图面后才替换当前工程，返回 project 和 scene |
| 导出项目文件内容 | `GET /api/project/file`，由 Python 序列化 JSON；浏览器写入用户选择的文件 |
| 当前后端文件路径 | `GET /api/project/location`，返回 `{path}`，内存项目为 null |
| 切换到浏览器文件 | `POST /api/project/browser-file`，清除后端旧路径，避免另存后再次写回原文件 |

新建项目不自动保存，不填默认 ARP，不复制基础数据、程序或图形。经纬度保持输入数值精度；机场标高和磁差暂为空。旧的 `POST /api/project/open`、`POST /api/project/save` 路径接口继续用于本机开发与由启动命令打开的文件。新建或浏览器打开后，没有后端文件路径的直接 save 请求返回 409，不覆盖上一个项目。

## 后端工具箱

五组、29 个任务入口由 Python 统一定义，Vue 只保留实际面板的接线。目前坐标工具提供 4 个动作，风螺旋工具包含已实现的 TAS、转弯性能、局部标称和单螺旋 4 个动作，关键位置计算提供常规离场 TP 预览；其余工具仍为待实现。完整职责与后续批次见[工具箱审查](../docs/software/toolbox-review.md)。

| 操作 | 接口 |
| --- | --- |
| 完整工具目录 | `GET /api/tools` |
| 一个工具的动作、真实调用路径和契约链接 | `GET /api/tools/{tool_id}`，例如 `coordinates`、`wind_spiral` |
| 经纬度/位置引用 → ARP 局部坐标 | `POST /api/coordinates/local-forward` |
| ARP 局部坐标 → 经纬度 | `POST /api/coordinates/local-inverse` |
| 真方位与椭球距离 → 位置 | `POST /api/coordinates/geodesic-direct` |
| 两位置 → 真方位与椭球距离 | `POST /api/coordinates/geodesic-inverse` |
| 局部标称预览 | `POST /api/nominal-turns/preview` |
| 单螺旋预览 | `POST /api/wind-spirals/preview` |

工具详情中的 `openapi_ref` 指向 `/openapi.json` 的真实操作定义，包括 body、query、path 和响应模型，不复制另一份字段 schema。旧计算和创建/更新路径继续使用，不增加一套通用执行端点。目录可用状态是后端范围，坐标面板尚未接入 Vue，因此其页面入口仍禁用。

坐标输入可用基础位置引用或 `{"kind":"coordinate","latitude_deg":…, "longitude_deg":…}`。`local-forward` 的槽名是 `position`；`local-inverse` 输入 `east_m`、`north_m`；`geodesic-direct` 输入 `origin`、`true_bearing_deg`、`distance_m`；`geodesic-inverse` 输入 `start`、`end`。程序用点引用基础对象时可以直接采用其 `position_ref`；当前坐标工具尚不接结果点引用。结果只返回坐标/距离，不登记基础记录；不自动转换磁方位、斜距或来源基准，保留当前 WGS84 开发假设。

预览与创建接收相同输入，返回 `result` 及 ARP 平面的 `map_track`/`map_spiral`，不返回已登记对象，不分配业务 ID 或写文件。显示 ID `preview:…` 仅用于临时覆盖层。正式创建不依赖预览，更新继续使用已有对象 ID；正式结果保存仍由“保存工程”触发。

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

基础定位点只装载 `sources` 中明确列有 `zwtn-01w.pdf` 的记录，其他航图局部位置留在输入资料中。输入应保留 01W 的全部 42 条点记录，包括 YUF 点；旧整理文件曾移除 YUF 点，需使用修订后的本机输入。导入器不会从导航台自动补造定位点。YUF 点与 YUF VOR/DME 台分别保存在 `fixes`、`navaids`，同址不合并，工具引用包含对象类型。本机候选的现有程序属性和构造结果已保留。

## 已有接口

| 操作 | 路由 |
| --- | --- |
| 读取当前工程及四类数据 | `GET /api/project` |
| 取得基础数据的米制展示几何 | `GET /api/map` |
| 真空速与转弯性能计算 | `POST /api/performance/tas`、`POST /api/performance/turn` |
| 打开、保存或另存 | `POST /api/project/open`、`POST /api/project/save` |
| 查看路径及其使用的点定义 | `GET /api/procedures/{procedure_id}/paths/{path_id}` |
| 查看相邻出现组成的航段引用 | 上述路径下 `GET /segments` |
| 引用已有用点、从基础位置添加点或添加高度事件 | 上述路径下 `POST /occurrences` |
| 重排 | `PATCH /api/procedures/{procedure_id}/paths/{path_id}` |
| 删除一次出现 | 上述路径下 `DELETE /occurrences/{occurrence_id}` |

路径添加已有用点只传 `point_use_id` 与 `after_occurrence_id`；后端核对本程序中的引用并创建一次新的出现。基础位置添加仍传 `position_ref` 和 `use` 属性，事件传 `event`。移除出现不删除程序用点或基础记录。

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
| `methods/performance.py` | 真空速、转弯及可选风参数的纯计算；类型放在 `model/performance.py` |
| `api/performance.py` | 两个不依赖工程状态的标量接口 |
| `execution/toolbox.py`、`model/toolbox.py` | 固定工具目录、动作和结果类别 |
| `api/toolbox.py` | 目录查询及真实 OpenAPI 操作关联 |
| `execution/coordinates.py`、`spatial/geodesic.py` | 坐标引用解析与椭球计算 |
| `tests/` | 独立的小型算例和相关行为检查 |

当前 Project 通过 `nominal_turns`、`wind_spirals` 保存已实现的局部转弯及单螺旋输入和参数结果；图层与其他方法不建空实现。[总体规格](../docs/software/data-contracts.md)描述后续接口范围；当前可调用内容以本页及生成的 OpenAPI 为准。

## 图面与坐标

`GET /api/map` 返回一个 `MapScene`：`frame` 明确投影定义与米单位；`arp`、`obstacles`、`fixes`、`navaids` 返回 `id + label + xy`；`runways` 返回 `id + label + ring`。响应内所有几何共用该 frame，ID 对应原始基础记录。它是本机展示接口，不作为经纬度 GeoJSON 导出。

本轮采用 ARP 为中心的椭球方位等距投影（AEQD）。pyproj 使用 `always_xy=True`，输入经度、纬度，输出东、北坐标，未改写源位置。WGS84 是本次 ZWTN 开发展示的明确假定，资料中的原始大地基准仍保持未确认。跑道轮廓使用已保存物理端位置及宽度；像素描边只是显示样式。[pyproj 轴序](https://pyproj4.github.io/pyproj/stable/api/transformer.html)、[PROJ AEQD](https://proj.org/en/stable/operations/projections/aeqd.html)

本机 ZWTN 的 163 个原始位置核对结果：最远约 396.76 km；采样位置的最大局部尺度偏差约 646.42 ppm（0.646 m/km）；正反算最大数值差约 2.14×10⁻¹⁴ 度。正反算数值差不代表源资料精度，也不表示两点间平面距离没有投影变形。因此该框架当前用于展示；专业计算接入时另按方法范围确定计算框架与距离含义，不直接将展示距离作为大地距离。

图面请求不会创建工程对象或修改文件；缩放、平移、选择、显隐和标注均由前端处理，不重复请求展示几何。程序路径没有连线冒充标称航迹，高度事件仍无计算位置。

## 真空速与转弯性能

本次按[风标 P793 恢复证据](../recovered/GeometryPrimitives/turn-parameter.md)实现，响应以 `model_id: "windmark.p793"` 标识。它是恢复模型的可对照实现，未把恢复报告中尚未确认的规章适用依据当作已确认结论；3°/s 上限属于这一模型，具体程序的坡度、温度和风规则由后续方法确定。

| 接口 | 输入 | 输出 |
| --- | --- | --- |
| `/api/performance/tas` | `ias_kt`、`altitude_m`、`isa_deviation_c` | `k`、`tas_kt`、`model_id` |
| `/api/performance/turn` | 上述三项、`bank_deg`、可选 `wind_kt` | 上述结果及 `rate_deg_s`、`uncapped_rate_deg_s`、`rate_limited`、`radius_m`、可选 `wind` |

输入均需明确填写；API 统一使用 kt、m、deg、°C。内部进入恢复转弯公式时以 `1 kt = 1.852 km/h` 换算。计算保持双精度，接口不进行显示舍入：

```text
K = 171233 × sqrt(288 + ISA温差 − 0.006496h) / (288 − 0.006496h)^2.628
TAS_kt = IAS_kt × K
rate = min(6355 × tan(bank_deg × π/180) / (π × TAS_kmh), 3)
radius_m = 1000 × TAS_kmh / (20 × π × rate)
```

提供风速时，`wind` 返回 `drift_deg`、`wind_radius_m`、`displacement_per_deg_m`、`displacement_90_deg_m`、`c6_distance_m`。分别对应 `asin(w/TAS)` 的角度值、`1000w/(20πrate)`、每转一度的风位移、90° 风位移和 `(TAS+w)×6/3.6`；这两式的速度使用 km/h。未提供风速时返回 `wind: null`，不构造无风默认结果。

只检查本次公式需要的条件：IAS 为正、坡度在 0° 与 90° 之间、温度底数和根号项为正；启用风参数时风速非负且不大于 TAS。非法输入返回带字段位置的 422，不截断、不改填默认值。数学定义域检查不等于程序规则或适用飞行包线判定。`tas` 不消费坡度与风；后续几何方法可直接调用这里的函数，不要求先从前端计算一次。

请求不修改当前工程，不登记设计对象，不生成几何。前端保留参数与结果的本次会话，工程保存不包含这个独立计算器。

恢复对照算例使用 IAS 300 km/h、高度 305 m、ISA +15°C、坡度 15°、风 60 km/h，TAS 显示 312.32 km/h、半径 2864.20 m、偏流 11.08°。预期来自既有恢复日志，检查容差对应其显示精度；另检查 3°/s 限幅、无风/零风、相关输入错误及接口不改变工程。

## 检查

```powershell
.venv/Scripts/python -m ruff check src tests
.venv/Scripts/python -m pytest -q
```

测试覆盖重复点、角色不同的使用、事件/重排/删除、保存重开、替换失败保留旧文件和 HTTP 操作。测试不依赖本机 ZWTN 文件。真实 ZWTN 数据另在本机做接入、引用和保存重开核对，不上传到公开仓库；这些检查不涉及 CAD。

## 标称局部转弯

已接入 `turn.nominal`：由起点与转弯点确定入航线，按性能半径接圆弧；可指定转角或连接圆外出口点。`POST /api/nominal-turns` 新建、`PUT /api/nominal-turns/{id}` 更新、`DELETE /api/nominal-turns/{id}` 删除。新建/更新返回 `{object, map_track}`；`GET /api/map` 的 `nominal_tracks` 返回展示点列和关键点。源数据保持不变。

`model/nominal.py` 定义实际输入/结果，`methods/nominal.py` 只构造局部几何，`execution/nominal.py` 装配引用及性能条件，`execution/workspace.py` 在完整成功后应用对象变更，`spatial/nominal_display.py` 生成展示近似，API 只绑定请求。以转弯点为计算原点，结果及坐标框架随工程保存；不拿 ARP 展示平面直接计算全部转弯。

构造证据、坐标精度、接口字段和当前范围见[局部转弯说明](../docs/software/nominal-turn.md)。尚未接入程序目标绑定、保护区或 CAD 输出。

## 单风螺旋

已接入 `wind_spiral.single` 的指定起止参数角动作，包含可选基圆、起始边和终止边。`POST /api/wind-spirals` 新建、`PUT /api/wind-spirals/{id}` 更新、`DELETE /api/wind-spirals/{id}` 删除；成功创建/更新返回 `{object, map_spiral}`。图面与工程各自的 `wind_spirals` 保存展示载荷及实际对象，结果按 `construction` 处理，不作为整段保护区。

共享直线、圆和圆弧归入 `model/geometry.py`。本方法的类型、构造、执行和显示分别位于各层的 `wind_spiral.py` 及 `spatial/spiral_display.py`；复用当前性能模型、位置解析和工程保存。曲线参数及辅助结果随工程保存，更新失败保留旧对象。字段、角度范围、采样精度与恢复依据见[单风螺旋说明](../docs/software/single-wind-spiral.md)。指定连接点、双/三螺旋尚未实现。

## 工程与程序图面的接口

`Project.map_views` 按 `project` 或程序 ID 保存图层显隐、标注、颜色与相机的米制中心/分辨率。`PUT /api/project/map-views` 更新内存设置，既有保存接口统一落盘；显示配置不调用专业计算、不修改基础数据。

`POST /api/nominal-turns` 与 `POST /api/wind-spirals` 可传查询参数 `procedure_id`，省略表示工程构造。归属由后端校验并保存，更新对象时保留，前端按该归属组织工程/程序构造目录及图层显示集合。现有对象默认为工程构造。

`GET /api/map` 的 `procedure_points` 按程序 ID 返回用点位置及原始位置引用；路径编辑响应同时返回该程序用点几何。前端可以直接取点，无须把程序用点另复制为基础定位点。

## 航段与绘图接口

航段由绘图产生，支持程序内一次创建并引用、共用和独用更新。名称为可选别名，省略时不生成业务名称；显示文字由起终点派生，旧名称在更新定义时保留。创建与更新先完成引用解析和几何计算再修改工程。前端支持连续取点绘制，两位置间大地线仍是当前唯一已接入的航段定义；保护区与转弯后续实现。接口及交互见[航段组织与直接绘图](../docs/software/shared-legs.md)。


## 常规离场 TP 距离及位置（后端预览）

`POST /api/key-positions/departure-tp/preview`，动作 `position.departure_tp`，已登记到“关键位置计算”工具。固定翼常规指定高度离场，依据与适用范围见[工具条件清单](../docs/software/tool-defaults.md)。这不是旁切/飞越或完整离场保护区算法。

```json
{
  "der": {"kind": "runway", "id": "runway-id", "direction_id": "direction-id", "role": "der"},
  "turn_altitude_m": 1120,
  "pdg_percent": 3.3
}
```

`turn_altitude_m` 是与 DER 同基准的绝对标高；省略 PDG 时取 3.3%，本切片只允许该值及更高设计梯度。输入只能引用 DER，不能把入口角色当作 DER；沿所选跑道方向的真方位计算，磁方位不参与。目标标高低于 DER 以上 120 m、DER 缺标高或真方位无效时明确返回 422，不替换输入；对象不存在为 404。

解析 `departure_end_id` 指向的显式 DER 位置及标高，不推断物理跑道端，也不以机场或入口标高补缺。提供净空道时，基础数据需已表达正确 DER 及其标高；本工具不自动修正跑道数据。

响应包括实际输入（含默认 PDG）、条款标识、DER 标高、5 m 起算高、真方位、未舍入距离、DER/TP 经纬度、ARP 展示框架及 TP 的 `xy`。距离依照 `(目标标高 - DER标高 - 5) / (PDG / 100)` 计算；TP 在明确 DER 处按所选真方位进行 WGS84 椭球正算，展示坐标另行投影。沿用当前开发坐标基准假定，不改写基础坐标。

预览无写入：不创建基础点、航图用点或程序对象，不保存文件，也不返回保护区或完整标称航迹。Vue 已接入参数面板及临时 TP 标记；航图采用结果及持久化已有下述后端接口，前端已接采用、更新与移除。`GET /api/key-positions/departure-tp/defaults` 从本方法输入模型返回 `pdg_percent` 默认值，前端不复制默认常量，没有另建全局默认条件配置。

检查使用独立合成跑道，验证默认及修改梯度、独立 DER/入口/物理端标高、相反方向、真磁方位区分、非法条件及缺引用、预览前后工程/磁盘不变；不载入用户 ZWTN 数据，不运行 CAD。

## 航图用点与 TP 采用（后端）

`Chart.points` 保存本图使用的位置引用及唯一属性，`Chart.departure_tps` 保存本图采用的 TP 有效输入/结果。旧 `Procedure.point_uses` 保持原样，不自动迁移；Vue 已接用点表与属性编辑，程序点序留待下一步。

| 接口 | 输入与行为 |
| --- | --- |
| `GET /api/charts/{chart_id}/points` | 返回用点属性、派生显示名称、经纬度、当前 ARP 平面 `xy` |
| `POST /api/charts/{chart_id}/points/adopt` | `position_refs` 批量选入定位点、导航台、ARP 或明确角色的跑道位置；重复引用返回已有用点，不覆盖属性 |
| `PATCH /api/charts/{chart_id}/points` | `point_ids`、`changes`；只改指定属性，`constraints` 中高度与限速分别更新，传 `null` 清空允许为空的字段 |
| `DELETE /api/charts/{chart_id}/points/{point_id}` | 移除本图用点；若为 TP，同时移除其计算结果，不删除项目基础记录 |
| `POST /api/charts/{chart_id}/departure-tps` | 与 TP 预览相同的输入，直接计算并采用，返回新用点；不接受客户端提交结果坐标 |
| `PUT /api/charts/{chart_id}/departure-tps/{point_id}` | 重新计算已采用的 TP，保留用点及结果 ID 和人工属性；不能将基础点替换为 TP |

新增基础用点属性为空；TP 采用时角色为 `TP`，其他属性不推定。显示名称由所引用对象及工具条件派生，不生成强制业务名称。批量选入及批量编辑在整批引用有效后应用，失败不留下半批修改；TP 计算失败保留旧结果。编辑先更新内存，显式保存才落盘，打开文件不重算。现阶段没有程序引用新航图用点，后续接点序时增加实际引用关系和删除限制。

`model/procedure.py` 定义航图用点及返回结构，`execution/chart_points.py` 处理选入、批量编辑、采用与更新，`api/chart_points.py` 只接 HTTP。TP 算法仍由既有方法与执行函数负责，没有另建结果注册器、通用配置或数据库。
