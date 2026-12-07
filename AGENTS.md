# 工程协作规则

## 当前开发方向

- 当前为独立软件的设计阶段，Python 后端、Vue 前端。入口为 `docs/software/architecture.md`；新代码分别放在 `backend/` 和 `frontend/`。
- 旧 `src/`、`tests/`、恢复资料及 CAD 工程保留作历史和专业方法参考。新软件不导入旧宿主代码，不开展旧工程迁移。
- 本轮仅建立设计与目录骨架；业务对象字段和首批工具规格明确后再实现业务代码。
- 不使用 SHA256 或文件指纹作为业务身份、变更判断或交付流程。对象用稳定 ID，版本由 Git 管理。
- 测试放在 `backend/tests/`，业务代码不得依赖测试。按变更运行必要检查，不为文档、空目录和普通访问器编写测试。
- 分支使用 `codex/<具体任务>`；提交说明写清对象和行为。遵循 `docs/software/workflow.md`，不提交无关工作区改动。

## AutoCAD运行与用户人工验收

- `CAD_DESKTOP_TESTS = HUMAN_ONLY`，永久默认。所有 AutoCAD 2026 真实运行测试及验收由用户手动执行。
- Codex 不得启动、关闭或操作 `acad.exe`、`accoreconsole.exe`、AutoCAD Core Console；不得通过 NETLOAD、脚本、COM、桌面自动化等方式间接测试，不操作 DWG 测试图。
- 静态源码审计、.NET 编译和完全不启动 CAD 的纯逻辑测试可按任务需要执行，必须与用户实机验收分别报告。
- 构建候选与调试产物放在独立 `artifacts/manual-review/` 目录，不覆盖固定 NETLOAD 目录，不结束用户 CAD 进程。
- 本规则覆盖旧材料中的自动 CAD 验收安排。
