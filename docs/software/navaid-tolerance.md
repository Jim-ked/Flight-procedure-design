# 导航设施定位容差：VOR 角容差预览

当前仅实现 VOR 单台角容差后端预览，登记在既有“导航设施定位容差”工具内。Vue 参数面板、正式构造保存及其他设施方法随后接入，不新增工具入口。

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

`model/navaid_tolerance.py` 定义实际输入/输出；`methods/navaid_tolerance.py` 取本方法角精度并构造平面边界；`execution/navaid_tolerance.py` 解析导航台、目标位置和项目投影；`api/navaid_tolerance.py` 绑定预览路由。没有通用容差注册器，也不复用 CAD 拾取和实体写入逻辑。

`backend/tests/test_navaid_tolerance.py` 检查两档精度、多方向左右关系、平移后的绝对坐标、边界半径无 DME 扩张、导航台与航图用点引用，以及预览不写入。已有工具目录检查核对实际 OpenAPI 路径。本机另外使用 HTN VOR/DME→TN804 核对 CM81E 的三条边界；没有运行 CAD。
