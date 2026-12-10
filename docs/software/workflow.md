# Git 分支与版本管理

使用现有 GitHub 仓库管理新软件。Python 与 Vue 在同一仓库中提交，一项前后端功能可以在同一 PR 中核对接口；旧 CAD 代码继续保留历史。不同功能通过短期分支推进，不复制出多份“最终版”代码目录。

## 分支与提交记录

| 项目 | 约定 | 例子 |
| --- | --- | --- |
| 主线 | `main` 保存已合并设计及可用实现；设计阶段不宣称应用已可运行 | 架构提交可以先合入 |
| 任务分支 | `codex/<具体任务>`，一个分支解决一个完整问题 | `codex/python-backend-design`、`codex/project-data-io`、`codex/wind-spiral` |
| 提交 | `类型(范围): 中文说明实际变化` | `feat(data): 支持导航台表编辑并更新关联要素` |
| 修复 | 说明触发条件与结果 | `fix(spatial): 补齐反向短圆弧的采样起点` |
| PR | 中文标题写明对象与行为；正文说明变化、验证、剩余限制 | `工程数据：接入 ZWTN 四类数据与保存重开` |
| 发布 | 达到可用里程碑再创建版本标签和 Release | `v0.1.0` 表示首个约定业务流程可用；现在不创建 |

类型只保留常用 `docs`、`feat`、`fix`、`refactor`、`test`、`chore`。避免“update”“最新版”“最终修复”等不可判断内容的记录。不把日期、验收次数和临时候选号层层拼进分支名。

工作流程为：从最新主线建分支，完成一个可核对的变更，运行相关检查，提交并推送，开草稿 PR，完成核对后合并。简单单任务 PR 通常压缩为一条有意义的主线记录；本身已清楚的多条独立提交可保留。使用 GitHub flow 的短分支方式即可，不另建长期 `develop`、测试版和发布版代码树。[GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow)

GitHub 不会自动消除冲突。减少冲突靠及时同步主线、按任务划分提交、避免不同分支同时重写公共模型。一个任务修改模型、接口和对应前端时，应在同一 PR 中完成。工作区有未提交内容时，创建独立 worktree，不擅自 stash、清理或重置他人改动。

## 当前仓库的衔接

项目多表与字段使用 `codex/project-data-tables`，依赖 `codex/chart-coordinate-design`。本轮只完成项目数据工作区：规范 CSV 导入/追加、字段与记录编辑、保存重开；航图引用和航图坐标另按既定顺序接入。文件格式 3 从源数据重建，旧格式不迁移。测试中用于构造方法算例的表工厂仅放在 `backend/tests/`。

`codex/f1-human-review` 与其现有草稿 PR 属于 CAD 阶段。新设计分支从 `main` 建立，只加入新设计、目录及开发规则，不合并旧分支尚未推送的提交。后续新软件任务在设计分支合入主线后从最新 `main` 开始，避免另生长期 Python 主线。

设计 PR 尚未合并期间，首个实现任务使用 `codex/project-data-paths`，临时以设计分支为 PR 基线，使代码改动可独立审阅。设计合入后再将实现 PR 转向 main；这只是任务依赖，不设长期第二主线。

Vue 数据与路径工作区使用 `codex/vue-data-workspace`，临时依赖 `codex/project-data-paths`。它只增加对应界面与交互检查，不重复提交后端实现；前序合并后按依赖顺序调整 PR 基线。

基础数据图面与表格联动使用 `codex/design-map`，临时依赖 `codex/vue-data-workspace`，只提交展示坐标、图面和联动增量。

首个标量工具使用 `codex/turn-performance`，临时依赖 `codex/design-map`，实现真空速与转弯性能接口及工具界面。

标称局部转弯使用 `codex/nominal-turn`，临时依赖 `codex/turn-performance`，实现几何计算、工程保存及图面编辑。

单风螺旋使用 `codex/single-wind-spiral`，临时依赖 `codex/nominal-turn`，接入参数曲线、辅助输出及对应编辑器。

桌面工作区使用 `codex/desktop-workspace`，临时依赖 `codex/single-wind-spiral`，集中调整工作区交互、工程／程序显示范围及构造归属。

定位点属性与风螺旋示例修正使用 `codex/point-data-spiral`，临时依赖 `codex/desktop-workspace`，补齐程序用点的报告与注记属性，区分风螺旋入航方向和起始边方向，并核对风位移包络。

工作区职责整理使用 `codex/workspace-responsibilities`，临时依赖 `codex/point-data-spiral`，合并重复导航命令、修复窗格收起和比例，并分开基础位置、用点引用、路径与构造结果的操作。

程序用点表样板使用 `codex/procedure-table-sample`，临时依赖 `codex/workspace-responsibilities`，恢复功能区，以一张真实用点表验证网格、图面、属性停靠页及工具取点的配合；不同时重写其余数据表。

后端工具箱使用 `codex/backend-toolbox`，临时依赖 `codex/procedure-table-sample`，统一五组目录与真实动作契约，增加坐标计算和已有构造的无写入预览；后续专业方法按统一审查中的批次接入。

基础点范围使用 `codex/zwtn-base-points`，临时依赖点位设计修订 `codex/point-data-boundaries`，只调整 01W 点集和同址点/导航台身份；结果点引用及新算法另作后续小步实现。

首个结果点引用使用 `codex/procedure-result-points`，临时依赖 `codex/zwtn-base-points`，只接通已有标称转弯出口的程序使用、更新及解除关系，不扩大专业算法范围。

航图与程序管理使用 `codex/chart-program-editing`，临时依赖 `codex/procedure-result-points`，增加人工命名、目录编辑和真实航图归属；共用航段计算后续单独实现。

项目文件操作使用 `codex/project-file-workflow`，临时依赖 `codex/chart-program-editing`，接入空启动、新建、浏览器打开/保存/另存为以及跨项目会话清理，不同时扩展基础数据编辑或航段计算。

当前远程为公开仓库。新提交只包含软件设计、源码与经选择的小型算例；本机 ZWTN 原始资料、完整数据整理产物、工作工程、日志、缓存和截图不自动上传。需要加入开发范例文件时，只加入明确选定、适合公开的文件。

初次核对时 `main` 没有分支保护或 ruleset。分支和 PR 约定是协作方式，尚不是服务器强制约束。首个可运行后端检查接入后，再考虑设置合并检查；当前不增加无法运行的 CI，也不强制增加一名额外审查者阻塞单人开发。

## 任务与版本记录

用 GitHub Issue 记录需要跨多次提交跟进的功能或问题，用 PR 记录实际改动。小改动直接 PR；不为每个文件、测试和设计段落建立工单。任务记录至少写清用户操作、预期结果和当前未确定项；PR 关联相应 Issue。

当前开发顺序见[架构设计](architecture.md)，对象字段与首批工具已在[接口规格](data-contracts.md)和[工具规格](tool-contracts.md)细化。本阶段先用该顺序作为工作清单，不额外建 GitHub Projects 看板或复制一份多状态台账。工具数量增长或多人协作后，再把 Issue 加入看板。

Git 提交记录保存开发过程；Release 面向用户说明可用功能与限制。软件版本、工程文件的简单格式版本、专业方法标识分别表达不同含义，不因每次提交就改工程格式版本，不用文件指纹维护另一套版本机制。

## 检查与产物

检查随变更选择，具体见[测试边界](../../backend/tests/README.md)。测试代码进入 Git，但测试运行结果、生成图件和本机虚拟环境不进入源码目录。只在实际存在可运行检查后接入 GitHub Actions；文档变更不触发全套专业计算或 CAD 测试。

数据与路径实现已有独立虚拟环境和必要测试；依赖版本随配置记录，按实际修改运行相关检查。当前开发包版本为 0.1.0.dev0，尚未创建发布标签或软件 Release。

航段组织使用 `codex/shared-leg-references`，临时依赖 `codex/project-file-workflow`。本轮仅增加后端航段草稿、程序有序使用、独用复制及保存关系；不转换旧点序，不加入计算或前端入口。

首个航段定义使用 `codex/geodesic-leg-definition`，临时依赖 `codex/shared-leg-references`，接入两位置间大地线的定义接口、数值与地图显示；尚不加入完整航段编辑表或转弯保护区。

航段表编辑使用 `codex/leg-table-editing`，临时依赖 `codex/geodesic-leg-definition`，在既有底部表格接入航图航段维护、程序有序引用、共用修改与独用复制；相关检查使用独立服务与工程副本，不以暂时无法人工检查为暂停条件。

目录嵌套修正使用 `codex/flatten-program-navigation`，临时依赖 `codex/leg-table-editing`，将功能入口移出航图—程序目录，复用一个航段表标签，不修改后台归属和引用模型。

重复操作收紧使用 `codex/direct-leg-workflow`，临时依赖 `codex/flatten-program-navigation`，合并航段新建/定义/程序引用与名称/定义编辑，点击对象直接进入工作区，复用图面标签并取消移除引用的二次确认。

直接绘图使用 `codex/draw-legs-without-names`，临时依赖 `codex/direct-leg-workflow`，参考风标的参数—取点—绘制流程，取消航段强制命名并接入连续取点；共用关系仍由后端维护。

常规离场 TP 后端使用 `codex/departure-tp-tool`，依赖设计规格 `codex/chart-points-tool-spec`；只接距离、位置和无写入预览，不同步重构航图数据或前端。

常规离场 TP 面板使用 `codex/departure-tp-panel`，依赖 `codex/departure-tp-tool`；接入同栏参数、方法默认值和临时地图标记，不创建基础点或航图用点。

航图用点与 TP 采用后端使用 `codex/chart-points-tp-adoption`，依赖 `codex/departure-tp-panel`；接入图级唯一属性、基础位置批量选入/改属性、TP 采用/更新及项目持久化。旧程序用点不自动转换，前端表格与程序点序分别后续接入。

本图用点界面使用 `codex/chart-points-table`，依赖 `codex/chart-points-tp-adoption`；接入同表选入、常用属性单元格/批量编辑、TP 采用和航图图层，撤下旧用点与点序入口。开发阶段不做旧兼容或迁移兜底。

用点约束与 TP 编辑使用 `codex/chart-point-constraints`，依赖 `codex/chart-points-table`；补齐高度/速度约束编辑、TP 恢复参数及原位更新、单项移除。复用现有后端，不引入旧兼容或迁移。

程序点序重建使用 `codex/program-point-sequence`，依赖 `codex/chart-point-constraints`；删除旧用点/路径模型及接口、组件，直接引用本图用点并接通排序/移除。ZWTN 导入仅准备基础数据，不自动转换旧程序样板。

航图用点接入工具使用 `codex/chart-point-tool-inputs`，依赖 `codex/program-point-sequence`；局部标称转弯与单风螺旋接受本图用点引用，明确槽位后由下拉框、表格或图面取点。TP 更新一并重算这两类已实现构造，全部成功才替换；不扩展直线输入或自动连续绘图。

绘图工具预览使用 `codex/drawing-tool-preview`，依赖 `codex/chart-point-tool-inputs`；接通既有两类后端预览接口，在现有图面显示临时曲线和预览数值。预览不写入，参数/上下文变化时清除；取消图面恢复的尺寸动画以保证定位尺度，不扩展专业公式、连续绘图或保护区。

坐标工具界面使用 `codex/coordinate-tool-panel`，依赖 `codex/drawing-tool-preview`；接通四项既有计算，复用位置选择并支持本图用点、TP 输入；结果只返回数值，不自动登记点或绘制保护区。

项目投影修正使用 `codex/project-gauss-kruger`，依赖 `codex/coordinate-tool-panel`；统一基础数据、用点、标称转弯与风螺旋的 CGCS2000 三度带 CM 坐标。ARP 只选带，不作为 XY 原点；删除 AEQD 与旧接口，不做旧工程兼容或转换。

VOR 单台角容差使用 `codex/vor-angular-tolerance`，依赖 `codex/project-gauss-kruger`；首步只接导航台与目标引用、方法规定精度及无写入后端预览。角容差与 DME 距离误差分开，不增加旧实现兜底或提前建立完整保护区。

VOR 角容差界面使用 `codex/vor-tolerance-panel`，依赖 `codex/vor-angular-tolerance`；复用既有停靠窗格、位置选择和预览生命周期，接入明确槽位的图表取点及三条临时边界线，不新增持久化或专业计算。

VOR 角容差构造保存使用 `codex/vor-construction-save`，依赖 `codex/vor-tolerance-panel`；接通直接生成、原位更新、删除、工程／航图归属、TP 联动及保存重开。名称由台站与目标派生，同图程序共用，不增加新管理层或旧兼容。

DME 距离容差使用 `codex/dme-distance-tolerance`，依赖 `codex/vor-construction-save`；首步只接显式斜距、设施引用与规章距离容差的无写入计算，不使用图面平距，不扩展容差弧或前端。

DME 同栏面板使用 `codex/dme-tolerance-panel`，依赖 `codex/dme-distance-tolerance`；在原容差窗格切换 VOR／DME，接入斜距单位显示、明确选台、计算结果及生命周期，不新增窗口或专业公式。

DME 斜距改正使用 `codex/dme-slant-correction`，依赖 `codex/dme-tolerance-panel`；读取导航台天线标高，按航空器绝对高度求名义水平距离，原窗格勾选调用。结果为局部水平距离，不直接用作格网半径；容差几何后续接入。

向台 VOR/DME 定位容差使用 `codex/vor-dme-homing-fix`，依赖 `codex/dme-slant-correction`；按明确场景条款接入三弧、径向边界和精确交点的局部后端几何。图面放置与前端后续接入，不扩展完整等待保护区。

跑道位置显示与航图数据引用使用 `codex/chart-data-references`，依赖 `codex/project-data-tables`；修正按用途行展示位置的重复，接入整表/指定记录引用与同图用点属性复用。人工导入会话在更新开发服务前单独保存，测试使用独立端口。

航图投影与引用图层使用 `codex/chart-projection-layers`，依赖 `codex/chart-data-references`；航图显式选择同基准投影，四类引用按表生成图层和只读 XY。旧工具的坐标接入按工具单独推进，当前不混用项目级绘图结果。
