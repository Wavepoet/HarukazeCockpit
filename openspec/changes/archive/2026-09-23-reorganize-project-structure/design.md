# Design

## Context

项目当前在根目录下直接放置了 4 个 Draw.io 图表文件（`.dio`）以及 `markdown/` 目录。在后续工程演进中，需要为规则引擎、数据持久化、容器部署及前后端代码开辟标准目录空间。具体业务背景见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 建立统一清晰的目录分层：文档/图表库 (`docs/`)、规则库 (`rules/`)、数据持久化 (`data/`)、部署编排 (`deploy/`)、前后端代码空间 (`backend/`, `frontend/`)。
- 保证文件迁移过程中已有 Markdown 设计文档正文内容 **100% 保持原样**，不发生任何意外篡改。
- 更新根目录 `README.md` 中的相对引用链接，确保图表与设计文档均能顺畅跳转。
- 通过 `.gitkeep` 保持各空目录的 Git 跟踪状态，并在 `data/` 下预置 `.gitignore` 规则防止运行时二进制卷被误提交。

**Non-Goals:**
- 不修改任何现有设计文档的文字内容或架构结论。
- 不编写实际的前后端业务代码（仅建立空工作区目录）。
- 不在当前会话中直接执行宿主机根目录自身的重命名（由用户在会话外按提示自主重命名）。

## Decisions

### 1. 采用 `docs/markdown/` 与 `docs/diagrams/` 组合
- **决定**：将现有的 `markdown/` 整体移动为 `docs/markdown/`，并将 4 个 `.dio` 统一归入 `docs/diagrams/`。
- **理由**：避免把 `markdown/` 直接原地重命名为 `docs/` 导致根目录缺乏分类层级；采用子目录分类能让纯文本设计规范与矢量架构图各得其所。
- **替代方案**：保持图表在根目录。*缺点：根目录文件过多且杂乱，不利于工程化协同。*

### 2. 空目录占位与 `.gitignore` 策略
- **决定**：在 `data/snapshots/`、`data/reports/`、`data/logs/`、`data/storage/`、`rules/command/`、`rules/code/`、`deploy/docker-compose/`、`backend/`、`frontend/` 中创建 `.gitkeep`。同时在 `data/` 中配置 `.gitignore` 忽略 `data/storage/*` 与 `data/logs/*` 中的实际运行时内容。
- **理由**：Git 默认不跟踪空文件夹，通过 `.gitkeep` 可以完整固化目录拓扑；忽略本地持久化数据可以防止大体积数据库与日志污染 Git 仓库。

### 3. 根目录 `README.md` 引用修复
- **决定**：同步将 `README.md` 中的 `./markdown/` 链接批量替换为 `./docs/markdown/`，将 `./*.dio` 替换为 `./docs/diagrams/*.dio`。

## Risks / Trade-offs

- **[风险] 相对路径变更导致文档间跳转失效** → **缓解方案**：在迁移完成后对根目录 `README.md` 及 `docs/markdown/服务架构与本地部署/README.md` 的索引链接进行全面路径验证。
- **[风险] 误触文档内容** → **缓解方案**：文件迁移完全通过操作系统文件移动指令（`mv`）完成，禁止对设计文档执行全量覆写。
