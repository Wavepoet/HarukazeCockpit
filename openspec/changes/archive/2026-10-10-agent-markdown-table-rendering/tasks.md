# Tasks

## 1. 依赖安装与 Markdown 解析配置

- [x] 1.1 在 `src/frontend` 中安装 `marked`、`dompurify` 及 `@types/dompurify` 依赖，并通过 `npm ls marked dompurify` 验证依赖正确安装
- [x] 1.2 配置 `marked` 解析器选项（启用 `gfm: true` 与 `breaks: true`）以及 `dompurify` 消毒管道，验证基础 Markdown 与 HTML 消毒功能

## 2. 驾驶舱视图重构与定制渲染器

- [x] 2.1 定制 `marked` 的表格渲染器，将输出包裹在具备 `.markdown-table-wrapper` 类的水平自适应滚动容器中
- [x] 2.2 定制 `marked` 的代码块渲染器，保持现有的终端风格卡片、顶部深色栏与大写语言徽标视觉呈现
- [x] 2.3 重构 `src/frontend/src/views/AgentCockpitView.vue` 中的 `formatMessageContent`，用标准 Markdown+DOMPurify 管道替换原有的硬编码正则逻辑

## 3. 主题系统样式适配与排版优化

- [x] 3.1 在 `src/frontend/src/assets/styles/main.css` 中添加 `.markdown-table-wrapper`、`table.markdown-table`、`th`、`td` 等样式规则，无缝适配 Warm 与 Notion 主题变量
- [x] 3.2 补齐有序列表 (`ol`)、无序列表 (`ul`)、引用块 (`blockquote`) 及标题 (`h1`~`h4`) 在 `.card-narrative` 内的视觉排版规范

## 4. 构建与端到端渲染验证

- [x] 4.1 在 `src/frontend` 执行 `npm run build`（`vue-tsc -b && vite build`），确保零类型错误与零构建告警
- [x] 4.2 发送包含典型 SRE 巡检多列表格（如接口状态、端口清单、BGP 邻居表）的测试消息，验证表格横向自适应滚动与富文本排版正确渲染
