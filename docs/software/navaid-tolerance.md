# 导航设施定位容差：VOR 角容差预览

当前实现 VOR 单台角容差后端及 Vue 预览，使用既有“导航设施定位容差”工具入口。正式构造保存及其他设施方法随后接入。

## 条件和依据

按 [AC-97-FS-005R1](https://www.caac.gov.cn/XXGK/XXGK/GFXWJ/202110/t20211022_209719.html) 表 I-2-2-1（PDF 第 58 页，印刷第 42 页），VOR 提供航迹引导时系统使用精度为 ±5.2°，不提供时为 ±4.5°。两者是 2SD 角容差，不能代替终端区保护区的外推扩张角。表下注释允许基于飞行测试调整 VOR 值；当前不实现这一调整分支，不开放任意精度输入框。

导航台通过 `station` 引用读取，当前只接受设施类型 `VOR`、`VOR/DME`；同址定位点不能代替导航台。`provides_track_guidance` 必须明确给出，不从程序名称或点角色推断。目标位置可以引用项目位置或航图用点（包括已采用的 TP），只用来确定方向和本次边界绘制长度。

旧风标 A3 在关闭 DME 绘图时仍以 `r + (460 + 0.0125r)` 延伸角边界和 KK 线，见[旧几何链](../../recovered/A3-FixTolerance/geometry-chain.md)。本实现独立处理 VOR 角容差：VOR/DME 引用也只使用 VOR 部分，不隐含启用 DME、斜距、KK 或两台交会。

## 几何含义

导航台 S 和目标 T 使用同一项目投影 XY。参考轴为 S→T，`r = |T-S|` 为格网平面距离；左右边界分别把向量 T-S 绕 S 旋转 +a、−a，绘制到半径 r。左/右以 S→T 为基准，不推断飞机进出台方向。结果保留三条解析直线，无采样重投影。

半径 r 仅限制本次显示长度，不是 DME 斜距，也不是距离容差。两条边界没有端部封闭线，不表达有限定位区或完整保护区；参考轴也不作为程序标称航段登记。场景后续需要 DME 或其他交叉设施时，由对应方法计算并组合。

## 接口

`POST /api/navaid-tolerances/vor-angular/preview`，动作 `tolerance.vor_angular`。

```json
{
  "station": {"kind": "navaid", "id": "HTN_VOR_DME"},
  "target": {"kind": "chart_point", "chart_id": "航图ID", "point_id": "本图用点ID"},
  "provides_track_guidance": true
}
```

响应含原输入 `inputs`、项目投影 `frame` 和 `result`：

| 字段 | 含义 |
| --- | --- |
| `role` | `angular_tolerance` |
| `rule_id` | 当前精度取值依据 |
| `system_accuracy_deg` | 单侧角容差（5.2 或 4.5），单位度 |
| `grid_distance_m` | S→T 的格网距离，单位米 |
| `reference_axis` | S→T 参考轴 |
| `left_boundary`、`right_boundary` | 从导航台出发的两侧边界，各含 `start`、`end` |

预览不分配业务 ID，不创建航图用点、图层或构造，不保存文件。不存在的引用返回 404；设施不适用、方向点重合或输入不完整返回 422，不改用其他设施、默认方位或默认引导状态。

## 实现与检查

Vue 复用原右侧停靠窗格。导航台下拉框只列 VOR/VOR-DME；目标位置复用位置选择器，包含本图用点。引导用途必须明确选择，精度只显示后端返回值。两个取点按钮分别指定输入槽，普通表格选择只高亮；导航台槽拒绝同址定位点与其他类型设施，目标槽允许从本图表格或图面选取。

“预览”显示橙色虚线角边界和灰色点划参考轴，无端部封闭线或填色；“定位预览”恢复并缩放图面。预览复用既有 `useDrawingPreview`，修改输入、切换视图、返回工具目录或收起窗格都会清除结果，迟到响应不回填。收起再打开保留本次输入，返回目录或切换视图重建面板。前端不计算角度或投影，不登记构造和图层。面板正文滚动、底部操作固定，不增加独立窗口或说明卡片。

`model/navaid_tolerance.py` 定义实际输入/输出；`methods/navaid_tolerance.py` 取本方法角精度并构造平面边界；`execution/navaid_tolerance.py` 解析导航台、目标位置和项目投影；`api/navaid_tolerance.py` 绑定预览路由。没有通用容差注册器，也不复用 CAD 拾取和实体写入逻辑。

`backend/tests/test_navaid_tolerance.py` 检查两档精度、多方向左右关系、平移后的绝对坐标、边界半径无 DME 扩张、导航台与航图用点引用，以及预览不写入。已有工具目录检查核对实际 OpenAPI 路径。本机另外使用 HTN VOR/DME→TN804 核对 CM81E 的三条边界；没有运行 CAD。

`frontend/tests/navaid-tolerance.spec.js` 使用隔离服务和合成工程，检查两档用途、图表取点、同址身份、失败与迟到响应、窗格收起、切换视图及不写入；同时复查已有标称、螺旋与坐标工具，覆盖共用预览与取点流程。实际 ZWTN 界面另检查 1366×720、1024×600 的显示。
