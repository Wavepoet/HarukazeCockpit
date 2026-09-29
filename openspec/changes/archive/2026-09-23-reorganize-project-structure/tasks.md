# Tasks

## 1. 文档与图表资产归档

- [x] 1.1 创建 `docs/diagrams/` 目录，将根目录下的 4 个 `.dio` 绘图文件（`服务架构图.dio`、`架构图-2.dio`、`流程图.dio`、`web前端页面.dio`）移动至该目录，并验证根目录下无 `.dio` 文件残留
- [x] 1.2 创建 `docs/` 目录并将现有 `markdown/` 目录完整移动至 `docs/markdown/`，验证所有 Markdown 文档完整存在且内容零篡改

## 2. 规则库与数据持久化目录初始化

- [x] 2.1 创建 `rules/command/` 与 `rules/code/` 规则仓储目录及 `.gitkeep` 占位文件，并验证目录存在
- [x] 2.2 创建 `data/snapshots/`、`data/reports/`、`data/logs/`、`data/storage/` 目录及各自的 `.gitkeep` 占位文件，并验证目录结构完整
- [x] 2.3 在 `data/` 目录下创建 `.gitignore` 忽略 `logs/*` 与 `storage/*` 的实际运行时数据，并验证规则有效性

## 3. 部署与工程开发目录骨架建立

- [x] 3.1 创建 `deploy/docker-compose/`、`backend/`、`frontend/` 工作区目录及 `.gitkeep` 占位文件，并验证目录存在

## 4. 门户导航链接更新与全量验证

- [x] 4.1 更新根目录 `README.md` 中的文档与图表相对路径引用（将 `./markdown/` 替换为 `./docs/markdown/`，将 `./*.dio` 替换为 `./docs/diagrams/*.dio`）
- [x] 4.2 运行路径检查脚本验证根目录 `README.md` 中所有引用链接均对应实际存在的本地文件
