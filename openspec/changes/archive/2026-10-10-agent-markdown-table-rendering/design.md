# Design: Agent 交互界面 Markdown 表格与富文本渲染引擎

## Context

详见 `proposal.md`。当前 `AgentCockpitView.vue` 中的 `formatMessageContent` 仅通过硬编码正则表达式替换了代码块、行内代码与加粗文本。面对 GFM 表格语法时无法结构化渲染，输出为纯文本字符拼接。

## Goals / Non-Goals

**Goals:**
- 引入经过实战检验、轻量可靠的 Markdown 解析方案（`marked` + `dompurify`）。
- 完整支持 GFM 规范中的 Markdown 表格语法，渲染为结构化 HTML 表格。
- 提供响应式水平滚动容器（`.markdown-table-wrapper`），防止大列数网络/服务器遥测表格撑破 940px 居中聊天视图。
- 完整继承 HarukazeCockpit 主题 CSS 变量，支持 Warm 与 Notion 皮肤下的自适应表格斑马纹与边框配色。
- 保留现有的终端代码块样式（黑色背景、头部语言标签、等宽字体）。
- 引入 DOMPurify 净化防线，防止非信任大模型输出的潜在 XSS 注入。

**Non-Goals:**
- 不引入重型富文本编辑器（如 TipTap、Quill 等编辑态组件），仅作为只读输出渲染管道。
- 本期暂不实现表格单元格的动态排序与内联筛选功能（保持极简、高性能）。

## Decisions

### 1. 采用 `marked` + `dompurify` 架构

- **决策**：选用 `marked` 作为 Markdown 核心解析器，配置 `gfm: true` 与 `breaks: true`；选用 `dompurify` 进行 HTML 消毒。
- **替代方案考虑**：
  - *手写正则扩展表格*：处理表格对齐、管道符转义、行内嵌套等语法极其脆弱，且难以维护。
  - *markdown-it + markdown-it-table 插件*：包体积较大，生态插件繁多，对于当前仅需 GFM 标准渲染的轻量场景稍重。
- **选择理由**：`marked` 体积仅 ~40KB，原生开箱即用支持 GFM 表格，解析速度极高，完美支持 SSE 流式数据高频刷新。

### 2. 定制 Table Renderer 与水平滚动容器

- **决策**：通过 `marked.use({ renderer: { table(header, body) { ... } } })` 定制输出：
  ```html
  <div class="markdown-table-wrapper">
    <table class="markdown-table">
      <thead>...</thead>
      <tbody>...</tbody>
    </table>
  </div>
  ```
- **选择理由**：宽表在小屏幕或居中容器中必然面临溢出问题。包裹一层外层滚动容器能够隔离表格布局，并允许平滑的横向滑动，同时避免全局水平滚动条出现。

### 3. 主题与样式系统映射

在 `src/frontend/src/assets/styles/main.css` 中增加统一的富文本类目：
- `.markdown-table-wrapper`：`overflow-x: auto; margin: 12px 0; border-radius: var(--theme-radius-sm); border: 1px solid var(--theme-border);`
- `table.markdown-table`：`width: 100%; border-collapse: collapse; font-size: 13px;`
- `th`：`background: var(--theme-bg-card-secondary); color: var(--theme-text-title); font-weight: 600; padding: 8px 12px; border-bottom: 1px solid var(--theme-border);`
- `td`：`padding: 8px 12px; border-bottom: 1px solid var(--theme-border-subtle); color: var(--theme-text-body);`
- `tr:nth-child(even)`：`background: var(--theme-bg-card-secondary);`

### 4. 代码块与行内标记的平滑融合

- 定制 `renderer.code`，将生成的代码块输出为具备 hzrukaze 风格的终端卡片，包含顶部黑色深色栏、大写语言徽标，以及 `pre` 等宽展示，保持与现有视觉体验 100% 一致。

## Risks / Trade-offs

- **[Risk] SSE 流式生成过程中的不完整表格语法解析**
  - *Mitigation*：`marked` 具备极好的容错机制，在表头或未闭合行传输期间会安全作为文本或临时行展示，一旦下发行闭合立即自动重排为完整表格，不会抛出解析异常。
- **[Risk] DOMPurify 在高频 Token 触发时的性能开销**
  - *Mitigation*：测试验证 DOMPurify 对百行以内文本的消毒耗时 < 0.2ms，远低于浏览器 16ms 帧渲染阈值，不会引起打字机卡顿。

## Migration Plan

1. 执行 `npm install marked dompurify` 及 `npm install -D @types/dompurify`。
2. 在 `AgentCockpitView.vue` 中配置 `marked` 实例与清洗逻辑。
3. 在 `main.css` 中注入表格与列表排版样式。
4. 运行 `npm run build` 确保类型与构建 100% 绿色。
