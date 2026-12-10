# 数据、程序与工具后端

当前项目数据采用多表与类型化字段，已接通 CSV 导入、编辑和文件保存重开。对应的 [Vue 工作区](../frontend/README.md)已接入。既有航图、程序和专业方法继续保留；航图引用与坐标工具按[新设计](../docs/software/chart-coordinate-design.md)分步接入，旧项目投影接口不是新坐标工具的完成状态。

一个项目组织一个机场的多张航图，每张航图组织多个程序。`Project.charts` 保存航图名称和可选图号，`Procedure.chart_id` 表达归属。名称由用户填写，不从机场、跑道或程序类型生成。

| 编辑 | 接口 |
| --- | --- |
| 项目重命名 | `PATCH /api/project`，`{name}` |
| 添加航图 | `POST /api/charts`，`{name, number?}` |
| 航图改名及图号编辑 | `PATCH /api/charts/{id}`，`{name, number?}` |
| 添加程序 | `POST /api/charts/{id}/procedures`，`{name, kind}` |
| 程序重命名 | `PATCH /api/procedures/{id}`，`{name}` |
| 程序归入航图 | `PUT /api/procedures/{id}/chart`，`{chart_id}` |
| 删除航图或程序 | `DELETE /api/charts/{id}`、`DELETE /api/procedures/{id}` |

删除程序移除其点序、所属构造和图面设置，保留航图用点；删除航图包含其程序、用点和图内结果。基础数据保留。

采用 Python 3.12、Pydantic 数据模型和 FastAPI 接口。一个进程持有一个工程，按操作直接调用函数。没有兼容旧文件的迁移器、通用仓储、任务队列、插件注册或异常兜底。载入文件时 ID 必须已经存在，只有新建对象时分配 ID。

## 项目文件

服务可用 `python -m fpd serve --port 8000` 空启动，或保留启动参数打开已有文件。没有活动项目时 `GET /api/project` 返回 null；需要项目的业务接口返回 409。Vue 提供新建、打开、保存和另存为。

| 操作 | 接口与行为 |
| --- | --- |
| 新建 | `POST /api/project/new`，输入 `name`、`airport_name`、`icao`、ARP 的 `latitude_deg`/`longitude_deg`、`geographic_datum`；返回 project |
| 从浏览器打开 | `POST /api/project/load`，请求为完整 Project；验证表数据后替换当前工程，返回 project |
| 导出项目文件内容 | `GET /api/project/file`，由 Python 序列化 JSON；浏览器写入用户选择的文件 |
| 当前后端文件路径 | `GET /api/project/location`，返回 `{path}`，内存项目为 null |
| 切换到浏览器文件 | `POST /api/project/browser-file`，清除后端旧路径，避免另存后再次写回原文件 |

项目新建、打开及基础表编辑不触发绘图或坐标计算；图面在进入航图工作区后单独请求。新建项目不自动保存，不填默认 ARP，不复制基础数据、程序或图形。经纬度保持输入数值精度；机场标高和磁差暂为空。旧的 `POST /api/project/open`、`POST /api/project/save` 路径接口继续用于本机开发与由启动命令打开的文件。新建或浏览器打开后，没有后端文件路径的直接 save 请求返回 409，不覆盖上一个项目。

文件 `format_version` 为 3；`tables` 保存字段定义和经纬度记录，地理基准明确选择 WGS84、CGCS2000 或 Beijing1954。旧格式不读取、不迁移。`Project.datasets` 仅为计算模块读取的业务对象视图，不序列化、不接收写入；编辑必须通过项目表操作。

## 项目表接口

| 操作 | 接口 |
| --- | --- |
| 标准字段/CSV 空模板 | `GET /api/project/tables/schema/{category}`、`template/{category}` |
| 读取 CSV 表头和前 20 行 | `POST /api/project/tables/inspect` |
| 全文件校验，不写入 | `POST /api/project/tables/preview` |
| 新建表/追加 | `POST /api/project/tables/import`，追加时指定 `target_id` |
| 修改单元格/批量/粘贴 | `PATCH /api/project/tables/{id}/records`，`[{record_id, field, value}]` |
| 新增/删除记录 | `POST .../{id}/records`、`POST .../{id}/remove-records` |
| 编辑字段 | `PUT .../{id}/fields`，字段定义、显式重命名映射、删除有值字段确认 |
| 重命名/删除表 | `PATCH /api/project/tables/{id}`、`DELETE /api/project/tables/{id}` |

类别为 `fixes/obstacles/navaids/runways`。导入请求包含 `category/name/datum/content/fields/target_id?`；要求输入地理基准与项目一致，未实现跨基准转换。可空标准列也保留表头，缺值留空；追加使用目标表的完整字段集合，包括自定义列。外部编号每表唯一，内部记录身份独立生成。批量先在副本完成校验，再替换整表；不自动覆盖重复编号或跳过错误行。

删除检查当前使用关系。空间字段尚未接入已有成果重算时，已使用记录不能直接改动这些字段；普通文字和自定义列可编辑。数据导入不建立航图引用。

## 后端工具箱

五组、29 个任务入口由 Python 统一定义，Vue 只保留实际面板的接线。目前坐标工具提供 4 个动作，风螺旋工具包含已实现的 TAS、转弯性能、局部标称和单螺旋 4 个动作，关键位置计算提供常规离场 TP 预览，导航设施定位容差提供 VOR 角容差预览；其余动作仍为待实现。完整职责与后续批次见[工具箱审查](../docs/software/toolbox-review.md)。

| 操作 | 接口 |
| --- | --- |
| 完整工具目录 | `GET /api/tools` |
| 一个工具的动作、真实调用路径和契约链接 | `GET /api/tools/{tool_id}`，例如 `coordinates`、`wind_spiral` |
| 经纬度/位置引用 → 项目投影 XY | `POST /api/coordinates/projection-forward` |
| 项目投影 XY → 经纬度 | `POST /api/coordinates/projection-inverse` |
| 真方位与椭球距离 → 位置 | `POST /api/coordinates/geodesic-direct` |
| 两位置 → 真方位与椭球距离 | `POST /api/coordinates/geodesic-inverse` |
| 局部标称预览 | `POST /api/nominal-turns/preview` |
| 单螺旋预览 | `POST /api/wind-spirals/preview` |

工具详情中的 `openapi_ref` 指向 `/openapi.json` 的真实操作定义，包括 body、query、path 和响应模型，不复制另一份字段 schema。计算和创建/更新使用各自端点，不增加一套通用执行端点。目录可用状态是后端范围；坐标工具四项动作已接入 Vue 同一停靠面板。

坐标输入可用基础位置引用、`{kind: "chart_point", chart_id, point_id}` 或 `{"kind":"coordinate","latitude_deg":…, "longitude_deg":…}`。航图用点由后端解析，包括本图 TP，不复制其坐标到输入或基础点库。`projection-forward` 的槽名是 `position`；`projection-inverse` 输入 `east_m`、`north_m`；`geodesic-direct` 输入 `origin`、`true_bearing_deg`、`distance_m`；`geodesic-inverse` 输入 `start`、`end`。结果只返回坐标/距离，不登记基础记录；不自动转换磁方位、斜距或来源基准。投影动作采用项目 CGCS2000 框架，椭球动作保留 WGS84 计算假设。

预览与创建接收相同输入，返回 `result` 及 项目投影平面的 `map_track`/`map_spiral`，不返回已登记对象，不分配业务 ID 或写文件。显示 ID `preview:…` 仅用于临时覆盖层。正式创建不依赖预览，更新继续使用已有对象 ID；正式结果保存仍由“保存工程”触发。

导航设施定位容差已增加 `POST /api/navaid-tolerances/vor-angular/preview`：读取 VOR/VOR-DME 导航台与目标位置，根据是否提供航迹引导取 ±5.2°/±4.5°，输出项目投影中的参考轴及两侧角边界。预览无写入；Vue 已接同栏参数、图表取点和正式构造的生成、更新、删除及保存；工程／航图归属见下述说明。输入、边界长度含义与规则依据见[VOR 角容差说明](../docs/software/navaid-tolerance.md)。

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
.venv/Scripts/python -m fpd import-zwtn '完整路径/ZWTN基础数据.json' '完整路径/zwtn.fpd.json' --geographic-datum WGS84
.venv/Scripts/python -m fpd serve '完整路径/zwtn.fpd.json' --port 8000
```

服务只监听本机 `127.0.0.1`。启动后在 `http://127.0.0.1:8000/docs` 调试接口；终端 Ctrl+C 停止。本阶段使用单进程，不启用多 worker。接口处理短小的本机读写和路径操作，尚未加入耗时计算。

`import-zwtn` 仅供开发人员从已整理的 ZWTN 源结构重建算例，须明确提供地理基准；命令中的 WGS84 仅演示参数，不代表源资料已声明该基准。它保留规范业务字段和既有坐标，不读 PDF、不猜坐标，不预建航图和程序。正常界面通过目录导入 CSV，新项目不内置 ZWTN。

基础定位点只装载 `sources` 中明确列有 `zwtn-01w.pdf` 的记录，其他航图局部位置留在输入资料中。输入应保留 01W 的全部 42 条点记录，包括 YUF 点；旧整理文件曾移除 YUF 点，需使用修订后的本机输入。导入器不会从导航台自动补造定位点。YUF 点与 YUF VOR/DME 台分别保存在 `fixes`、`navaids`，同址不合并，工具引用包含对象类型。本机候选的现有程序属性和构造结果已保留。

## 程序点序

`Procedure.point_sequence` 只保存 `{id, chart_point_id}`。同一航图用点可在程序中重复经过，各次经过有独立 ID；角色、通过方式、报告要求及约束仍只存在于 `Chart.points`。程序中“点序”复用底部表格，选择本图用点追加、上移/下移、定位、移除一次经过；不增加路径管理层级，不自动生成航迹或保护区。

| 接口 | 输入与行为 |
| --- | --- |
| `GET /api/procedures/{id}/point-sequence` | 返回有序经过及实时解析的本图用点 |
| `POST /api/procedures/{id}/point-sequence` | `{point_ids: [...]}` 按给定顺序追加，可重复；整批引用有效后应用 |
| `PUT /api/procedures/{id}/point-sequence` | `{occurrence_ids: [...]}` 完整排序，不允许遗漏或重复经过 ID |
| `DELETE /api/procedures/{id}/point-sequence/{occurrence_id}` | 只移除一次经过，保留航图用点 |

跨航图点不能进入程序点序。仍有点序引用时，移除用点返回 409 并列出程序；带点序或航段引用的程序不能直接换图。删除程序保留本图用点。保存/重开保持经过 ID、顺序及共享属性，打开时不推算或迁移旧数据。

旧 `point_uses`、`paths`、`PointUseRef`、旧标称转弯出口采用方式及对应接口/组件已删除，旧结构文件直接校验失败。高度事件、标称出口的新航图采用方式及按点序调用专业绘图方法未实现，不建立兼容入口。

## 航图用点作为工具输入

局部标称转弯与单风螺旋的位置槽支持 `{kind: "chart_point", chart_id, point_id}`，直接引用本图采用的基础位置或 TP。此引用只能用于所属航图内的程序构造；工程级构造仍使用基础位置。坐标计算也支持该引用，但只返回数值、不保存构造归属。直线航段尚未扩展此输入。

更新 TP 时，先在候选状态中重新计算引用该点的上述两类构造及引用该 TP 的 VOR 角容差，全部成功才一起替换，保留构造 ID、输入引用和程序归属；失败保留原 TP 与全部构造。被这些构造引用的用点不能删除，所属程序不能直接换图。保存与打开保留引用及结果，不重新计算，不向基础定位点库复制坐标。

## 代码入口

| 文件或目录 | 内容 |
| --- | --- |
| `model/` | 当前实际使用的数据与程序类型 |
| `projects/zwtn.py` | 已整理数据到当前模型的明确字段映射 |
| `projects/storage.py` | 工程 JSON 读写 |
| `projects/references.py` | 基础位置与跑道角色引用解析 |
| `api/sequence.py` | 程序点序的追加、重排与移除 |
| `projects/tool_points.py` | 已实现构造的航图用点引用与归属检查 |
| `execution/workspace.py` | 一个工程的操作入口 |
| `api/`、`app.py` | 请求类型、路由和服务组装 |
| `spatial/project_projection.py` | 项目 CGCS2000 三度带投影转换 |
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

全项目采用 CGCS2000 三度带 CM 高斯—克吕格投影，与旧 fpd 的 `Cgcs2000Projection.cs` 约定一致。按 ARP 经度计算带号 `floor((lon + 1.5) / 3)`，中央经线为带号乘 3，EPSG 为 `4509 + 带号`。当前接受 ARP 经度 `[73.5°, 136.5°)`；不支持的项目明确拒绝，不回退到其他投影。所有点共用项目中央经线，跨带点也不单独换带。

绘图 X=E、Y=N，假东距 500000 m，假北距 0 m，比例因子 1；使用 `always_xy=True` 明确经纬度与东、北轴顺序。ARP 只用于选带，不作为 XY 零点。ZWTN 使用 CM81E、EPSG:4536，现有 ARP 数值投影为 E=398921.804510 m、N=4101368.810886 m。图面向上为格网北（GN），不能直接视为真北。[EPSG:4536](https://epsg.io/4536)、[pyproj 轴序](https://pyproj4.github.io/pyproj/stable/api/transformer.html)

现有经纬度数值在 CGCS2000 椭球上投影，不执行 WGS84→CGCS2000 等基准转换，也不把未确认的资料基准改写成 CGCS2000。椭球正反算、TP 和大地线继续使用已明确的 WGS84 椭球计算；投影距离与椭球距离分别保留含义。标称转弯和风螺旋在同一项目平面构造、采样及显示，移除了逐对象 AEQD 和二次转换。

投影正反算对照旧 fpd 的独立 PROJ 参考值，覆盖固定中央经线的跨带点；ZWTN 另核对 TN806→TN804 的标称转弯与同条件风螺旋起点、圆心衔接。数值一致性不代表源资料精度或投影变形为零。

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

`model/nominal.py` 定义实际输入/结果，`methods/nominal.py` 只构造局部几何，`execution/nominal.py` 装配引用及性能条件，`execution/workspace.py` 在完整成功后应用对象变更，`spatial/nominal_display.py` 生成展示近似，API 只绑定请求。直接在项目投影 XY 中构造，结果及同一投影框架随工程保存；显示采样不再重投影。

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

响应包括实际输入（含默认 PDG）、条款标识、DER 标高、5 m 起算高、真方位、未舍入距离、DER/TP 经纬度、项目投影框架及 TP 的 `xy`。距离依照 `(目标标高 - DER标高 - 5) / (PDG / 100)` 计算；TP 在明确 DER 处按所选真方位进行 WGS84 椭球正算，展示坐标另行投影。沿用当前开发坐标基准假定，不改写基础坐标。

预览无写入：不创建基础点、航图用点或程序对象，不保存文件，也不返回保护区或完整标称航迹。Vue 已接入参数面板及临时 TP 标记；航图采用结果及持久化已有下述后端接口，前端已接采用、更新与移除。`GET /api/key-positions/departure-tp/defaults` 从本方法输入模型返回 `pdg_percent` 默认值，前端不复制默认常量，没有另建全局默认条件配置。

检查使用独立合成跑道，验证默认及修改梯度、独立 DER/入口/物理端标高、相反方向、真磁方位区分、非法条件及缺引用、预览前后工程/磁盘不变；不载入用户 ZWTN 数据，不运行 CAD。

## 航图用点与 TP 采用（后端）

`Chart.points` 保存本图使用的位置引用及唯一属性，`Chart.departure_tps` 保存本图采用的 TP 有效输入/结果。Vue 已接用点表、属性编辑及程序点序；旧程序用点结构已移除，不迁移。

| 接口 | 输入与行为 |
| --- | --- |
| `GET /api/charts/{chart_id}/points` | 返回用点属性、派生显示名称、经纬度、项目投影平面 `xy` |
| `POST /api/charts/{chart_id}/points/adopt` | `position_refs` 批量选入定位点、导航台、ARP 或明确角色的跑道位置；重复引用返回已有用点，不覆盖属性 |
| `PATCH /api/charts/{chart_id}/points` | `point_ids`、`changes`；只改指定属性，`constraints` 中高度与限速分别更新，传 `null` 清空允许为空的字段 |
| `DELETE /api/charts/{chart_id}/points/{point_id}` | 移除本图用点；若为 TP，同时移除其计算结果，不删除项目基础记录 |
| `POST /api/charts/{chart_id}/departure-tps` | 与 TP 预览相同的输入，直接计算并采用，返回新用点；不接受客户端提交结果坐标 |
| `PUT /api/charts/{chart_id}/departure-tps/{point_id}` | 重新计算已采用的 TP，保留用点及结果 ID 和人工属性；不能将基础点替换为 TP |

新增基础用点属性为空；TP 采用时角色为 `TP`，其他属性不推定。显示名称由所引用对象及工具条件派生，不生成强制业务名称。批量选入及批量编辑在整批引用有效后应用，失败不留下半批修改；TP 计算失败保留旧结果。编辑先更新内存，显式保存才落盘，打开文件不重算。程序点序直接引用本图用点；删除仍有引用的用点会返回实际使用程序。

`model/procedure.py` 定义航图用点及返回结构，`execution/chart_points.py` 处理选入、批量编辑、采用与更新，`api/chart_points.py` 只接 HTTP。TP 算法仍由既有方法与执行函数负责，没有另建结果注册器、通用配置或数据库。

## DME 距离容差（后端数值）

`POST /api/navaid-tolerances/dme-distance/calculate` 接受 `station: {kind: "navaid", id: "…"}` 与正数 `slant_range_m`（米），只允许 DME、VOR/DME 引用。返回原输入与 `result.tolerance_m`，单侧容差按 `460 + 0.0125 × slant_range_m` 计算，不经显示舍入。10 NM 输入为 18520 m，返回 ±691.5 m。

该动作登记在既有“导航设施定位容差”任务中，输出数值，不产生工程对象或图层。它不读取目标 XY 或高度，也不将格网距离解释为斜距；Vue 已接同栏面板，容差几何后续接入。依据和接口边界见[导航设施定位容差](../docs/software/navaid-tolerance.md#dme-距离容差数值计算)。

`POST /api/navaid-tolerances/dme-slant-correction/calculate` 另外接收 `aircraft_altitude_m`（与天线同基准的绝对高度），从台站读取天线标高，返回原斜距容差及 `correction` 中的高度差、名义水平距离和改正量。缺标高或斜距小于高度差绝对值返回 422，不补值。此处水平距离采用局部直角三角形关系，不是项目格网半径，不生成容差弧，详见[名义斜距改正](../docs/software/navaid-tolerance.md#dme-名义斜距改正)。

## 向台 VOR/DME 定位容差（后端局部几何）

`POST /api/navaid-tolerances/vor-dme-homing-fix/preview` 接受与斜距改正相同的输入，只允许同址 `VOR/DME`。按 R1 I-4-3 附录 C §C.3.3.4.1.1.2 生成 Ds、Ds−d1、Ds+d1 三弧、±5.2° 径向边界及标称点／四个交点。输出的 `coordinate_space` 为 `station_radial_local_m`：台站原点、+X 向外径向、+Y 径向左侧，不是项目 XY。

目前只返回局部解析构造，要求 Ds>d1；不注册项目点、构造或图层，尚未接图面放置及前端。它是向台等待／直角航线基本构造中的定位容差部件，不包含出航限制和完整保护区。接口、坐标与算例见[方法说明](../docs/software/navaid-tolerance.md#向台-vordme-定位容差局部解析几何)。
