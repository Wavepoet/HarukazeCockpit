# Proposal: Agent 交互界面 Markdown 表格与富文本渲染增强

## Why

在当前的 SRE 智能运维驾驶舱中，AI Agent 的诊断和巡检输出经常包含大量结构化数据（如 BGP 邻居收敛表、端口监听与服务清单、链路延迟矩阵、配置版本 Diff 对比等）。当前驾驶舱的前端文本格式化采用简易的手写正则替换，无法解析 GitHub Flavored Markdown (GFM) 表格语法，导致表格内容直接以带有竖线 `|` 的原始纯文本渲染，在移动端或分栏窄屏下极易换行错位，严重影响运维人员的阅读和决策效率。

现在引入标准轻量的 Markdown 解析引擎与 GFM 表格扩展，不仅能彻底解决表格渲染问题，还能补齐标题、引用块、有序/无序列表等常见富文本语法，并通过 HTML 消毒防线杜绝 XSS 风险。

## What Changes

1. **引入轻量级 Markdown 解析与消毒生态**：
   - 在前端引入 `marked`（轻量级 GFM Markdown 解析库）和 `dompurify`（及 `@types/dompurify`，用于流式 HTML 安全消毒）。
2. **替换简易正则为标准 Markdown 渲染管道**：
   - 重构 `AgentCockpitView.vue` 中的 `formatMessageContent` 方法，支持 GFM 标准表格、行内代码、多级标题、列表、引用块等富文本标记。
   - 保持现有命令代码块（```bash 等）的终端样式与首行语言标签徽标。
3. **驾驶舱专属 GFM 表格样式定制**：
   - 添加 `.markdown-table-wrapper` 响应式水平滚动容器，防止宽表撑爆 940px 居中聊天卡片布局。
   - 适配当前的系统主题配色变量（`--theme-border`、`--theme-bg-card-secondary`、`--theme-text-title`、`--theme-text-body`），提供优雅的斑马纹交替底色、紧凑单元格内边距及表头加粗。
   - 对表格中的 IP、端口、接口名等技术字段保持清晰的排版体验。

## Capabilities

### New Capabilities
<!-- 无新增顶层能力规范 -->

### Modified Capabilities
- `web-cockpit-frontend`: 增强 AgentCockpitView 交互界面的消息渲染规范，明确要求对 AI 输出的 GFM 表格、列表、代码及富文本进行结构化排版、水平自适应滚动与 DOMPurify 安全消毒。

## Impact

- **受影响的前端依赖**：`src/frontend/package.json`（新增 `marked` 与 `dompurify`、`@types/dompurify`）。
- **受影响的视图与样式**：
  - `src/frontend/src/views/AgentCockpitView.vue`（替换 `formatMessageContent` 实现）。
  - `src/frontend/src/assets/styles/main.css`（添加 Markdown 专用表格、列表及排版样式表）。
- **后端与 API**：无破坏性改动，后端流式数据格式无需变更。
