# Python 后端

后端采用单进程、按业务职责分包的结构。当前只有目录和检查配置，尚未提供服务启动入口、业务实现或测试用例。

| 目录 | 放置内容 |
| --- | --- |
| `src/fpd/model/` | 跨模块使用的工程、引用、几何和结果数据结构 |
| `src/fpd/projects/` | 四类基础数据、工程读写与内存工程状态 |
| `src/fpd/procedures/` | 程序、路径、点使用关系和设计对象定义的操作 |
| `src/fpd/spatial/` | 单位、坐标框架、大地计算和基础几何 |
| `src/fpd/methods/` | 专业方法的输入、规则和计算 |
| `src/fpd/execution/` | 装配输入、执行计算、应用变更和管理结果 |
| `src/fpd/exports/` | DXF、表格及静态图输出 |
| `src/fpd/api/` | Vue 调用入口、请求响应与错误映射 |
| `tests/` | 独立于业务包的必要测试和少量算例 |

模块内先按具体业务放文件。某个工具从一个文件开始，复杂后再拆；不预建 29 套空工具类，也不为每个模块重复建立 controller/service/repository 三层。

具体依赖与接口见[架构设计](../docs/software/architecture.md)。`pyproject.toml` 当前只集中配置 pytest 和 Ruff；首个业务切片再加入包构建配置、运行依赖和环境锁定。运行依赖与开发检查依赖分别声明。

采用 `src` 布局，实施阶段通过虚拟环境中的可编辑安装使用 `fpd` 包，避免测试依赖当前目录偶然能导入代码。[Python Packaging 指南](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
