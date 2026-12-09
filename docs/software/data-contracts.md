# 公共对象与编辑接口

本稿细化[后端架构](architecture.md)中的目标对象与接口。工程使用一份 JSON；以下集合是文件内部结构，不要求用户维护多张文件或建立数据库。当前已实现数据与路径子集，以及具体的 `nominal_turns`、`wind_spirals` 输入/结果集合（见[局部转弯接口](nominal-turn.md)、[单风螺旋接口](single-wind-spiral.md)）；以下通用设计对象结构仍为后续规格，未实现的字段不建空占位；实际字段、响应和路由以[后端说明](../../backend/README.md)及 OpenAPI 为准。

## 当前目标：项目数据、航图用点、程序点序

2026-12-09 修订。航图用点集合、批量选入/改属性与常规离场 TP 采用已实现后端接口；前端已接本图用点表、常用字段编辑及 TP 采用，约束编辑及 TP 更新/移除已接，程序点序待接。此节替代下文旧点序样板的属性归属与多份 PointUse 设想，现有用户工程不自动转换。

- 项目数据保存障碍物、定位点、跑道、导航台四类公共事实。程序目录从航图开始，下一层是程序；项目只在标题和文件操作中出现。
- 航图保存本图采用的用点及唯一一套属性；同一航图中的程序共用它。没有程序级属性副本、覆盖值或“独立设置”。
- 程序只引用本图用点，确定点序及必要的段间条件。重复经过一个点可以有多次出现，但仍引用同一个航图用点。
- 通过方式、报告要求、角色、点位高度/速度约束和注记归航图用点；工具性能参数、容差规则和保护区参数归具体工具。本项目不为假设的同图属性差异增加分支。

目标最小结构：`Chart.points = [{id, position_ref, role, passing, reporting, constraints, annotation}]`；程序点序每次出现只保存 `id` 与 `chart_point_id`。高度事件仍为条件，不预造坐标。此结构不要求新建通用设计对象、结果注册器或数据库。

### 四类数据与选入

| 对象 | 项目管理 | 在航图设计中的使用 |
| --- | --- | --- |
| 障碍物 | 标识、位置、顶标高；地面标高和自身高度按资料提供 | 作为背景或评价输入，不批量变成航图用点 |
| 定位点 | 点名、位置 | 多选后一次加入本图，引用基础位置 |
| 跑道 | 尺寸、方向、入口/DER/物理端位置及标高 | 选定方向与位置角色，由工具读取；不复制进基础点表 |
| 导航台 | 类型、位置、频率/波道、相关台高 | 可以引用其位置；需要设施条件的工具读取台站本体。与同址定位点不合并 |

当前四类数据有结构和查看能力，专用 ZWTN 载入已实现；面向用户的分类型导入、校正和批量编辑尚未完成。项目文件打开不算四类数据导入。后续只实现已选定输入格式，不建立万能字段映射器；坐标优先、极坐标反算次之、相对距离最后，已确定坐标不重复换算。

### 同一张表的交互

航图中“从项目选入”批量选择位置，成功后直接显示在航图用点表。重复选入同一个类型和 ID 返回已有用点，不另建属性副本；同址不同对象仍可分别采用。程序中选择该集合确定点序，不先建立另一份程序点。

常用字段在单元格编辑，多选后只批量改指定字段；没有相关要求的字段可空。切换“本图全部用点/当前程序用点”只改变显示范围，编辑均作用于同一航图用点。项目全部点仅作为候选或可选背景，不能混作程序已采用点。属性侧栏只处理复杂内容，不作为每条记录的必经入口。

已实现 `POST /api/charts/{chart_id}/points/adopt` 批量选入和 `PATCH /api/charts/{chart_id}/points` 批量改属性，后者接收 `point_ids + changes`，只改明确给出的字段，包括高度与限速分别更新；通过方式、报告要求及高度约束可显式清空。列表响应包括用点、显示名称、经纬度及当前 ARP 平面的 `xy`。程序点序提交仍待实现，目标为 `procedure_id + occurrences`，位置项引用 `chart_point_id`。采用位置、编辑属性、确定顺序分别表达动作，不要求用户手动维护内部关系。

删除程序只解除其引用；移除航图用点前列出仍使用它的程序；删除航图不删除项目基础数据。工具生成的命名位置由本图采用，引用结果而非复制屏幕坐标。结果关联及整组替换沿用工具职责，补齐具体方法时再接工具间输入。

当前后端在 `Chart.points` 保存本图唯一属性，基础位置仅存引用；同址的点与导航台可分别选入，障碍物不在选入范围。常规离场 TP 通过 `POST /api/charts/{chart_id}/departure-tps` 一次计算、保存结果并建立用点，不要求先预览或手工登记结果对象。结果在同图的 `departure_tps` 内保存，用点引用 `{kind: "departure_tp", object_id}`；这是文件内部关系，不增加用户管理层级。更新 `PUT /api/charts/{chart_id}/departure-tps/{point_id}` 保留用点 ID 与人工属性。移除该用点同时移除对应 TP 结果。

此阶段程序点序还不能引用航图用点；前端以本图用点表显示该集合。开发阶段不做旧数据兼容或自动合并，开发算例按当前结构重建。程序点序接入时再实现相应使用检查，不将当前“无引用可移除”误作最终删除规则。基础位置的引用与 TP 有效输入/结果随项目 JSON 保存，打开不重新计算，显示舍入不写回。

### 现有样板的处理边界

`Procedure.point_uses`、逐条属性侧栏和路径追加入口是旧实现。旧范例中 TN823 曾保存两种角色，这与本轮同图单套属性约定不一致：仅列为历史数据差异，不据此保留新模型的属性副本，也不在文档阶段自动合并或猜测应采用的属性。业务改造时在独立样例中验证明确的一套属性，现有用户工程本轮不改写。

后续先补工具，之后再接点序驱动的有限连续绘制；航段或构造清单仅供查看和返回编辑，不是绘制前必须建好的管理对象。

## 工程与基础数据

工程最少包含 `format_version`、`id`、`name`、`airport`、`datasets`、`procedures`、`design_objects`、`results`、`layers`。`frames` 保存计算坐标框架，`calculation_frame_id` 指向本工程采用的米制框架；`view` 保存需要恢复的展示设置。新工程允许程序、结果和图层集合为空，平面计算开始前再确定计算框架。

`datasets` 仅有 `obstacles`、`fixes`、`runways`、`navaids` 四类。共用字段为稳定 `id`、显示名称和可选 `sources`。名称、公布代号与 ID 分开，改名不改变引用；新对象分配一次随机 ID，已导入记录的 ID 可以沿用并保持不变。不同类型通过带类型的引用区分，不对坐标或名称计算身份。

| 对象 | 最少业务字段 | 可选字段及说明 |
| --- | --- | --- |
| Airport | `id`、`icao`、`name`、`arp` | 机场标高、参考温度、磁差、资料坐标基准；当前工具不用的字段可空 |
| Obstacle | `id`、`ident`、`name`、`position` | `top_elevation_m`、`ground_elevation_m`、`own_height_m`、类型和备注；评价所需顶标高缺失只影响相应评价动作 |
| Fix | `id`、`label`、`position` | 公布名称、来源；IAF/FAF 等角色不写在基础定位点上 |
| Navaid | `id`、`ident`、`facility_type`、`position` | 名称、频率及单位、频道、DME 天线标高、`facility_group`；组合内 LOC/GP/DME 仍是独立记录 |
| Runway | `id`、`name`、`length_m`、`width_m`、`positions`、`directions` | 公布距离、坡度等按实际资料保存 |

ZWTN 默认基础数据为 29 项障碍物、42 条定位点、2 条跑道和 11 条导航设施。定位点限定为 `zwtn-01w.pdf`（页内标题 0W-1）的全部 42 个条目，包括 YUF 点；YUF VOR/DME 台独立保留。导入器已限制基础点范围，本机候选工程已按此调整。

点与导航台可以同名、同址，身份由对象类型与 ID 共同确定。`{"kind":"fix","id":"YUF"}` 与 `{"kind":"navaid","id":"YUF_VOR_DME"}` 分别引用点和台站；不会按相同坐标合并，不自动转换对象类型，也不因一方坐标修改而自动修改另一方。需要一个位置的工具可读取所选对象的位置，需要导航设施的工具仍须引用设施对象。

单一 `source` 转成 `sources` 列表，障碍物的 `published_elevation_m` 对应顶标高。公布双单位值和原始文字放在只读 `published` 信息中，不作为另一份可编辑计算参数；来源信息不进入日常操作界面。

### 默认点集与程序设计位置

2026-12-08 对原表、运行工程及现有引用逐项核对：

| 当前定位点记录 | 数量 | 调整后的归属 |
| --- | --- | --- |
| 01W 点表中的基础定位点 | 42 | 默认载入 `datasets.fixes`；原有 41 个沿用 ID 和坐标，恢复 YUF 点表记录 |
| 其他航图中的局部公布坐标点 | 6 | 留在本机范例资料，设计相应程序时按需要采用 |
| 其他航图中的同台方位/距离点 | 41 | 留在本机范例资料，设计时明确引用台站、方向与距离语义 |
| 其他航图中的方位/距离交会点 | 30 | 留在本机范例资料，设计时确定方法、输入与所取交点 |

后 77 条不默认加入工程基础定位点，也不批量预建成程序用点。它们是已整理的范例资料，不等于用户正在设计的程序已经有了这些点。即使有明确坐标，也不能只凭“能定位”就升级为基础数据。原始资料及整理成果保留，实施调整时只改变工作工程的装载范围。

当前 RNP RWY11L 的 7 条用点引用 6 个基础点：TN806、TN823、TN822、TN804、TN802、TN800；TN823 分别作为 IAF 和复飞目标。现有标称转弯与单风螺旋引用 TN806、TN804。以上引用均在保留范围内，77 条额外记录没有被这些对象引用。本步仅替换候选工程的基础点集合，用点 ID、路径出现、已编辑属性与构造结果均保持原值。

**角色与位置归属分别判断。** TN802 在程序中作为 FAF，基础位置仍来自 01W。设计计算得到的 FAF、TP 等位置则归所属设计对象，程序用点引用该对象的命名点结果；切点、容差边界点和曲线采样点留在结果内。只有确实要用于路径或后续工具的命名点，才建立使用引用。达到某高度的转弯条件先保存在路径事件中，其位置由对应方法求得，不能仅凭一个高度预先填入坐标。

当前 `PointUse.position_ref` 已支持基础对象，以及标称局部转弯的 `turn_exit` 结果点。结果引用为 `{"kind":"result","object_id":"…","part_key":"turn_exit"}`，只能引用工程构造或当前程序的构造。它表示圆弧出口，不能与出航直线末端的输入目标点混淆。用点只保存引用，不复制坐标；图面按来源结果的计算框架转换位置。

本步没有扩展现有工具的输入：`PositionRef` 仍为基础位置，`PointUseRef` 才增加该结果引用。工具之间的结果输入、连锁重算和其他关键点待具体方法需要时接入；不增加通用结果注册器或另一套点库。直接输入坐标的程序位置也留待实际位置构造方法实现。

界面保留同一“数据 / 程序 / 图层”栏，基础表及现有工具的定位点候选已随数据收窄为 42 个。YUF 点与 YUF 台分别列在定位点、导航台组内，图面坐标可以重合。程序用点表显示本程序实际采用的位置及用途。

路径的“添加路径项”已增加“构造结果”选点范围，只列出工程及当前程序的标称转弯出口；一次添加建立用点和路径出现。属性页的“编辑构造”返回来源参数，修改成功后更新所有引用该出口的程序图面。既有用点 ID、属性草稿和路径出现不变。现有工具的取点仍限定基础位置，不能把结果点假装成基础点继续计算。

路径移除引用后仍保留用点；没有路径引用的用点可在属性页“删除用点”，对应 `DELETE /api/procedures/{procedure_id}/point-uses/{point_use_id}`。仍有路径引用时返回 409 并列出路径；构造仍有用点引用时也返回 409 并列出程序。解除关系后才能删除来源构造，不留下无法解析的点。

### 跑道位置由同一所有者维护

`Runway.positions` 是跑道内的具名位置记录，每项包含 `id`、`position` 和可选 `elevation_m`。方向保存 `id`、`designator`、`physical_end_id`、`threshold_id`、`departure_end_id`，以及分别公布的真/磁方向。角色引用同一位置时，坐标只存一份。

ZWTN 当前入口与物理端重合，方向 A 的 DER 指向相反物理端；使用同一位置 ID 即可。将来出现内移入口时，增加该入口位置并修改 `threshold_id`，不改动物理端。DER 的高程取其引用位置，不能误取本方向入口高程。跑道中的这些位置不加入定位点表。

### 位置与换算

`Position` 保存 `latitude_deg`、`longitude_deg` 和 `definition`。资料原字符串、公布精度与来源按需保留。`definition.kind` 为 `coordinate`、`polar`、`bearing_distance_intersection` 或 `relative`：坐标型直接使用坐标；派生型另外保存原点引用、方向、距离及实际分支等生成条件。这些现存整理记录并不是已经接入软件的可执行设计方法，不能直接拿旧推算坐标充当新工具已计算的结果。

已整理坐标在接入、打开和保存时不重新反算，不再次舍入。只有位置定义或其实际引用输入改变，才重新计算受影响的派生位置。直接编辑派生点的坐标相当于把定义改为 `coordinate`，原推导只留作资料记录，不能在下一次打开时悄悄覆盖手工修改。

资料声明的坐标基准和计算采用的框架分别保存。ZWTN 整理数据的资料水平/垂直基准为空，已有部分推算使用 WGS84 椭球；两者如实保留，不能据此把全部资料标成 WGS84 或 CGCS2000。这不是重新补数要求，也不阻止使用既有数据。

`frames` 中的米制计算框架记录 `id`、投影定义或局部框架定义、轴向、单位和原点。首个空间计算实现时选定并核对 ZWTN 范围内的变形；在此之前不把经纬度直接传给平面算法，也不沿用旧 CAD 工程投影配置。首版采用固定的工程框架，方法内部临时局部坐标由空间层转换回工程框架。接口中的每份平面几何必须引用明确的 `frame_id`。

当前基础数据图面使用单独的 `MapScene.frame`，整个响应共用 ARP 局部 AEQD 展示框架。它未登记为工程计算框架，未增加工程持久化字段；已核对的变形和基准假定见[后端说明](../../backend/README.md#图面与坐标)。

## 引用只表达目标

| 引用 | JSON 形式 |
| --- | --- |
| 基础点/台站/障碍物 | `{"kind":"fix","id":"…"}`，对应 `navaid`、`obstacle` 同形 |
| ARP | `{"kind":"airport","role":"arp"}` |
| 跑道位置 | `{"kind":"runway","id":"…","direction_id":"…","role":"der"}`；另有 `threshold`、`physical_end` |
| 设计结果 | `{"kind":"result","object_id":"…","part_key":"turn_exit"}` |
| 一次平面拾取 | `{"kind":"coordinate","frame_id":"…","x":0,"y":0}` |
| 一次地理坐标输入 | `{"kind":"geographic_coordinate","latitude_deg":0,"longitude_deg":0}` |

结果部件的 `part_key` 由方法按语义定义，例如 `track`、`turn_exit`、`primary_left`。它不依赖采样点序号；更新后某部件不存在，相关引用变成待处理，不能自动改指向另一条线。引用只保存身份，已解析坐标由执行层装配给方法，不在每个工具中复制基础位置。

坐标零值合法，取消用前端交互状态表示。台站类输入同时检查其实际设施类型；一个普通坐标不能代替工具需要的 VOR/DME 设施资料。

## 程序与路径（旧样板实现记录）

项目现已增加 `charts:[Chart]`，`Chart` 包含 `id`、人工输入的 `name`、可选 `number`；`Procedure.chart_id` 指向所属航图。新建程序必须明确航图，既有范例的 null 表示尚待人工归入。航图与程序改名保留身份，归入航图保留用点和点序；名称不根据基础数据推导。实际编辑接口见[后端说明](../../backend/README.md)。

以下点序契约描述当前样板，不作为共用航段的最终规格。后续航段具有独立身份，供同一航图中的多个程序按序引用；不把旧 `Path` 批量改名为程序。

| 对象 | 字段 | 含义 |
| --- | --- | --- |
| Procedure | `id`、`name`、`kind`、`chart_id`、可选 `runway_ref`、`point_uses`、`paths`、可选 `published` | `kind` 为 departure/arrival/approach；复飞属于进近内部；原文、公布剖面和限制可先保留在 published |
| PointUse | `id`、`position_ref`、`role`、可选 `passing`、可选 `reporting`、`annotation`、`constraints` | 一个位置在本程序里的使用条件；已支持基础引用及标称转弯出口引用 |
| Path | `id`、`name`、`purpose`、`occurrences`、可选 `segment_settings` | 有序出现及必要航段设置；purpose 可为主路径、过渡或复飞 |
| Occurrence | `id`、`anchor` | 本路径中这一次出现的位置或条件 |
| SegmentRef | `path_id`、`from_occurrence_id`、`to_occurrence_id` | 旧点序中一对相邻出现，不作为共用航段身份 |

固定点的 `anchor` 为 `{"kind":"point_use","point_use_id":"…"}`。相同使用可以出现在多条路径，也可以在一条路径重复出现，每次出现有不同 ID。基础位置相同但角色、通过方式、报告要求、注记或约束不同，则使用不同 PointUse；界面仍只需一次“添加点”操作。

基础定位点只提供名称与坐标。`Position.definition` 保留既有坐标整理记录，不以“定位依据”列出现在基础表或属性栏，也不用于判定程序图符。程序用途 `role`、通过方式 `passing`（fly_by/fly_over）、报告要求 `reporting`（compulsory/on_request）是不同维度；未指定保留 null，不能从一个维度推断另一个。`annotation` 保存程序内的设计注记，不改写基础名称。这延续 FPD 的基础点与程序用点职责划分，不继承其 DWG 或图元身份机制。

路径添加接口已区分三种请求：`{point_use_id, after_occurrence_id}` 直接引用已有用点；`{position_ref, use, after_occurrence_id}` 从基础位置建立/复用程序用点；`{event, after_occurrence_id}` 添加高度事件。引用已有用点时使用其稳定 ID，不提交可编辑属性副本。

当前用点修改接口为 `PUT /api/procedures/{procedure_id}/point-uses/{point_use_id}`，请求包含 role、passing、reporting、annotation、constraints，返回 `{point_use, map_points}`。修改保留原用点 ID、位置引用、基础坐标和路径出现 ID；编辑器列出引用该用点的路径。`MapUsePoint` 携带 passing、reporting、annotation，图符按程序属性绘制，不依据坐标获取方式绘制。

本轮只为基础定位点引用接入报告点／航路点图形：明确报告要求后，按要求与强制报告区分空心／实心；旁切与飞越区分外圈。未指定报告要求保留普通工作点，不将其显示成“按要求报告”。导航设施的组合符号仍以后续对应设施实现为准。图形语义核对 [ICAO Annex 4，附录 2，第 121 项](https://www.bazl.admin.ch/dam/de/sd-web/CcuOn5AWypLl/icao_annex_4_aeronauticalcharts.pdf#page=152)，工作区像素尺寸不作为最终制图尺寸。

`constraints` 首轮只表达实际用到的高度与最大 IAS。高度包含 `value_m`、`relation`（at/at_or_above/at_or_below/unknown）以及可选原文；公布相对高单独保留，不能与绝对标高互相覆盖。没有明确关系的公布高度保留未知，不擅自变成“等于”。既有样例中的 pending_coding 描述不构成等待 0C 编码表的前置条件。

编辑 PointUse 会影响引用它的各处，编辑器显示其实际使用范围。原先拟定的“独立设置”动作取消；目标模型统一使用航图用点属性。

当前相邻出现对只用于点序查询。早期设想的 `segment_settings` 不继续实施，具体飞行定义与共用关系将在独立航段对象中确定。基础点删除与点序移除引用仍是两种不同操作。

### 高度触发位置

ZWTN 范例的复飞包含“爬升至某高度后转弯”。对应出现保存 `anchor={kind:"altitude_event",altitude_m:…,relation:"at_or_above"}`，不伪造一个基础定位点，也不提前写入零坐标。

设计对象以起始位置、爬升条件和该事件为输入，输出 `event_position`；结果通过 `bindings` 将该点对应到具体出现 ID。事件定义与计算出来的位置分开，避免设计对象为了计算事件位置又依赖自己的输出。计算所需条件尚未填写时，路径列表能显示该事件，图面不画一个虚构转弯点。

旧样板曾将同一基础位置分别保存为 PointUse 与约束；该做法不作为新目标模型。等待等局部机动仍作为设计对象，后续按实际方法细化，不增加第四类程序。

## 设计对象与结果

`DesignObject` 的最少字段：`id`、`name`、`method_id`、`target`、`inputs`、`parameters`。`target` 为空表示独立工具任务；程序内使用时包含 `procedure_id` 和一个或多个出现/航段引用。独立任务也属于当前工程，可以保存、重开和再次编辑。

方法、输入和参数集中存于对象。方法专有参数在 `methods` 内解析；公共模型不汇总所有工具字段。首版参数约定长度/标高为 m、速度为 kt、角为 deg、时间为 s、温差为 °C，并在字段名中标明。方法内部需要 km/h 或 rad 时集中换算。磁方向额外带 `reference:"magnetic"` 及其采用的磁差；构造参数角不带地理方位含义。

`ResultSet` 与来源设计对象一一对应，字段为 `object_id`、`state`、`parts`、`values`、可选 `tables`、`bindings` 和本次采用的 `rule_id`。`state` 仅为 current/stale；未成功计算的对象没有结果集。计算失败属于本次响应，不把旧结果替换为一个空的“失败结果”。

| 结果内容 | 必要字段 |
| --- | --- |
| 几何部件 | `part_key`、`role`、`frame_id`、`geometry` |
| 数值 | 量名、数值、单位；例如 radius、m |
| 结果表 | 列名与单位、行值、关联对象引用 |
| 事件位置绑定 | `path_id`、`occurrence_id`、`part_key` |

几何先支持 point、line、arc、polyline、polygon；专业参数曲线使用明确的 `curve_type + definition`，显示采样作为可重建数据。多边形有外环和孔洞；一份主区或副区可以有多个部件。算法只输出实际存在的角色，不为每种方法补空主区、副区或伪保护带。

| geometry.type | 必要内容 |
| --- | --- |
| point | `coordinates:[x,y]` |
| line | `start:[x,y]`、`end:[x,y]` |
| arc | `center:[x,y]`、`radius_m`、`start_angle_deg`、`sweep_deg` |
| polyline | `coordinates:[[x,y],…]`、`closed` |
| polygon | `exterior:[[x,y],…]`、`holes:[ring,…]`；环首尾坐标重复以闭合 |
| parametric_curve | `curve_type`、方法定义的 `definition` 和参数范围；需要时附显示采样 |

平面结果采用 x 向东、y 向北，坐标单位为 m。圆弧定义的角从正 x 轴起算，逆时针为正；有符号 sweep 表示方向，不依赖屏幕 y 轴向下的绘制习惯。地理方位从北起算的转换由空间层完成。构造角、地图方位、屏幕角不能混用。

`role` 区分 nominal_track、primary_area、secondary_area、tolerance_boundary、construction、key_point。换线型/显隐在图层配置中处理；真正增加或减少辅助构造属于方法输出选择。渲染近似和专业曲线定义分别保存，导出不得把显示采样精度当成计算精度。

## 展示配置与编辑状态

`Layer` 包含 `id`、`name`、`source`、`visible`、`style`，可选筛选、父组和显示比例范围。`source` 引用四类数据，或引用某个对象/程序的结果及角色。分组只影响组织与绘制次序。属性表是同一数据源的视图，不增加第五类业务数据。

选中项、排序、当前拾取槽和对象草稿由 Vue 管理。数据层的过滤不会默默改变工具输入；工具输入所选记录时，明确提交当时的引用列表。派生结果表只读，点击结果回到来源对象的同一编辑器。

## 首轮调用接口

首版同时提供可直接调用的 Python 应用函数和薄 HTTP 路由。HTTP 统一使用 `/api` 前缀；当前只有一个活动工程，接口不再要求每次重复选择工程 ID。

| HTTP 路由 | 关键请求 | 返回 |
| --- | --- | --- |
| `GET /api/project` | 无 | 当前工程快照；无活动工程时为 null |
| `POST /api/project/new` | 人工项目名、机场名、ICAO、ARP 经纬度 | 空项目及其显示场景；不复制范例数据 |
| `POST /api/project/load` | 浏览器读取的完整 Project | 项目及其显示场景；验证成功后才替换当前工程 |
| `GET /api/project/file` | 无 | Python 序列化的项目 JSON，由浏览器写入所选文件 |
| `POST /api/project/open` | 开发期已选本机工程路径 | 完整工程快照 |
| `POST /api/project/save` | 当前文件或另存目标 | 保存文件信息 |
| `PATCH /api/data/{kind}/{id}` | `changes` | 修改记录及相关过期对象 ID |
| `POST /api/data/{kind}` | 新记录 | 记录及 ID |
| `DELETE /api/data/{kind}/{id}` | 记录目标 | 删除结果；仍被使用时返回具体引用位置 |
| `POST /api/charts/{chart_id}/procedures` | 人工名称、类型 | 指定航图下的新程序 |
| `POST /api/procedures/{id}/paths` | 名称、用途 | 新路径 |
| `POST /api/procedures/{id}/paths/{path_id}/occurrences` | 已有 `point_use_id`，或 `position_ref` 与本次用途，或高度 `event`；以及插入位置 | 创建/复用的 PointUse、新出现和受影响目标 |
| `PATCH /api/procedures/{id}/paths/{path_id}` | `changes` 或完整的新出现 ID 顺序 | 更新路径及受影响目标 |
| `PATCH /api/procedures/{id}/point-uses/{use_id}` | 用途/约束修改 | 更新使用定义及受影响目标 |
| `PATCH /api/procedures/{id}/paths/{path_id}/occurrences/{occurrence_id}` | 高度事件修改，或独立设置本次用途 | 更新出现及受影响目标 |
| `DELETE /api/procedures/{id}/paths/{path_id}/occurrences/{occurrence_id}` | 本次出现 | 更新路径，保留基础位置，列明需要重定目标的设计对象 |
| `GET /api/tools` | 无 | 五组任务、方法动作、输入槽和实现状态 |
| `GET /api/tools/{tool_id}` | 工具 ID | 实际 HTTP 操作和 OpenAPI 契约链接 |
| `POST /api/performance/tas`、`POST /api/performance/turn` | 对应动作的类型化参数 | 数值，不创建设计对象 |
| `POST /api/coordinates/{action}` | 本动作的位置引用/坐标/距离/方位 | 坐标与数值；四个实际 action 见后端说明 |
| `POST /api/nominal-turns/preview`、`POST /api/wind-spirals/preview` | 对应创建接口的参数 | 无写入的结果与显示几何 |
| `POST /api/nominal-turns`、`POST /api/wind-spirals` | 方法参数及可选归属 `procedure_id` | 新对象与结果；已有对象用相应路径下的 `PUT /{object_id}` 更新 |
| `GET /api/design-objects/{id}` | 对象 ID | 原参数、引用和已有结果；直接用于回到编辑器 |
| `DELETE /api/design-objects/{id}` | 对象 ID | 删除对象及自有结果；列明仍引用它的任务 |
| `PATCH /api/layers/{id}` | 显隐、样式等 | 更新展示配置，不触发计算 |
| `POST /api/exports` | 对象/程序范围、格式、设置 | 已有结果的输出文件 |

这些是首轮按业务能力确定的路由，不要求同一批全部实现。程序/路径本身的改名、删除随路径编辑切片补充；导入使用数据接入服务，ZWTN 不通过前端逐条 POST。ID 放入 URL 时进行编码，不能直接拼接带斜杠的公布跑道名称。

已实现方法采用独立类型化端点，早期设想的通用 scalars/design-objects calculate 分发入口不再实施。当前可调用接口以[后端说明](../../backend/README.md)和运行时 `/openapi.json` 为准；其余编辑/输出行仍是后续范围。

浏览器打开/另存已采用 File System Access API。前端持有用户选择的文件句柄，不尝试取得完整磁盘路径；Python 负责载入校验、业务状态和 JSON 序列化。启动命令指定路径的开发方式继续保留。项目可为空启动，新建及浏览器载入的项目没有后端磁盘路径。文件句柄不进入 Project 业务模型，也不要求用户重新组织数据目录。

表格首版直接使用工程已加载的小规模记录做筛选排序，不为每次选行请求后端。编辑响应只返回变更内容；计算成功时按 object_id 整组替换结果，避免前端自行判断哪些旧曲线要删。存在 stale 结果时输出接口返回具体对象，用户更新后再输出，不静默混合新旧条件。

字段问题返回 `{code, message, fields}`，`fields` 使用输入字段路径；缺引用给出目标。字段/方法输入问题对应 HTTP 422，目标不存在为 404，仍有引用的删除冲突为 409。新建计算失败不创建空对象，更新失败保留旧对象和结果。每个编辑目标只有一个在途计算，输入期间的新草稿保留为下一次请求，旧响应不回填覆盖草稿。

请求响应结构示意见[接口样例](examples/contracts.json)。其中坐标与数值为人工构造的接口样例，不是 ZWTN 数据或算法核验结果。
