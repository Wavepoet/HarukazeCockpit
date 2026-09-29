# Proposal

## Why

hzrukazeCockpit 项目目前根目录下平铺了多个 Draw.io 架构图文件（`.dio`）与设计文档目录，缺乏面向后续工程开发、轻量规则引擎存储、本地 Docker Compose 部署及关键数据持久化的标准化目录结构。为了使项目从“架构探索与设计阶段”平滑迈入“工程化开发与持续交付阶段”，需要对工程目录层级进行统一重构与骨架初始化，建立清晰的高内聚模块边界。

## What Changes

- **文档与图表资产归拢**：
  - 新建 `docs/diagrams/` 目录，将根目录散落的 4 个 `.dio` 绘图文件收纳归档。
  - 将现有 `markdown/` 目录平移至 `docs/markdown/`，不修改文档正文内容，保持各模块设计完整。
  - 更新根目录 `README.md` 中的相对引用链接，确保图表与设计文档均能正常跳转。
- **规则引擎文件仓储骨架初始化**：
  - 新建 `rules/` 目录及其子目录 `rules/command/`（实时命令策略）与 `rules/code/`（代码审计策略），作为轻量规则引擎的磁盘文件存储源（File Store）。
- **持久化与存证中心目录建立**：
  - 新建 `data/` 目录及其子结构：
    - `data/snapshots/`：设备配置变更前后的原始备份快照。
    - `data/reports/`：运维验收报告与证据成果。
    - `data/logs/`：受管设备原始 PTY 会话交互日志。
    - `data/storage/`：Docker Compose 容器本地持久化挂载卷（PostgreSQL、OpenBao、Temporal 等）。
  - 在各空目录下放置 `.gitkeep` 保留结构，配置 `.gitignore` 防止运行时二进制数据混入代码版本库。
- **开发与部署工作区占位**：
  - 新建 `deploy/docker-compose/` 作为基础设施编排目录。
  - 新建 `backend/` 与 `frontend/` 作为后续自研后端与 Web 驾驶舱前端的代码工作空间。

## Capabilities

### New Capabilities
- `project-structure`: 定义 hzrukazeCockpit 模块化工程目录规范，包括文档/图表归纳、规则库骨架、持久化数据卷分级及开发部署工作区。

### Modified Capabilities
- (无现有能力变更)

## Impact

- **文件路径迁移**：
  - `markdown/*` 移动至 `docs/markdown/*`
  - `*.dio` 移动至 `docs/diagrams/*.dio`
- **链接与文档引用**：根目录 `README.md` 中的相对跳转链接需同步更新为 `docs/` 下的有效路径。
- **文档内容**：本次变更严格遵循“仅整理目录结构，不修改已有设计文档正文”的原则。
