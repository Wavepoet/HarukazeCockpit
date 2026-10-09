# Design: Web 前端基于 WebUI-2 风格与 DIO 图纸重构设计

## Context

见 `proposal.md`。当前前端代码库位于 `src/frontend/`，技术栈为 Vue 3 (`<script setup>` + TypeScript) + Vite 6 + Pinia 3 + TailwindCSS 3。

本次设计针对用户明确指出的核心缺陷进行纠偏：
1. **彻底纠偏视觉与空间布局**：完全还原 `WebUI_demo/2` 的赤陶暖色大底色（`#d4a088`）、毛玻璃侧边栏、`max-w-[940px]` 居中流式卡片、大圆角与浮动输入舱，杜绝全宽硬边框混入。
2. **全面对齐系统图纸**：依据 `docs/diagrams/web前端页面.dio`，重塑 7 大顶级模块的页面与组件架构。
3. **净化首页与侧边栏**：新设【设置中心】（`SettingsView`），将换肤与运行模式切换彻底收纳进【系统设置】子面板。

## Goals / Non-Goals

**Goals:**
- **7 大顶级视窗交付**：严格按照 `web前端页面.dio` 呈现：`DashboardView`（仪表盘）、`AgentCockpitView`（Agent 操作界面）、`AgentMonitorView`（Agent 监控界面）、`ConnectionConfigView`（链接配置）、`AgentPermissionsView`（Agent 权限设置）、`LogsReportsView`（日志与报告仓库）、`SettingsView`（设置中心）。
- **WebUI-2 布局与卡片规范统一度 100%**：所有页面均置于统一的 WebUI-2 暖色赤陶舞台与卡片阴影体系下。即使切换至 Notion 皮肤，依然严格保持 WebUI-2 的大圆角、悬浮卡片与居中布局，仅变更色彩 Token。
- **配置项收纳隔离**：在 `SettingsView` 中清晰划分系统设置、AI 设置、策略设置与监控设置，实现配置的即时持久化（Local Storage + Pinia）。
- **Mock/Live 双模丝滑兼容**：在【系统设置】中切换 Mock 模式后，7 大页面均能自适应展现逼真的本地仿真数据或实时后端 API 数据。

**Non-Goals:**
- 本重构不引入全屏路由哈希跳转破坏单页桌面 HUD 体验，继续沿用 KeepAlive 动态组件无缝切换架构。
- 不修改后端核心 REST/WebSocket/Temporal 协议接口，保持现有 API Client 契约稳定。

## Decisions

### 1. 视窗导航映射决策：由 6 视窗扩充为 7 视窗
- **决策内容**：根据 `web前端页面.dio`，将侧边栏 Tab 调整为：
  1. `view-dashboard`（仪表盘）
  2. `view-chat`（Agent 操作界面）
  3. `view-monitor`（Agent 监控界面）
  4. `view-connections`（链接配置）
  5. `view-permissions`（Agent 权限设置）
  6. `view-logs-reports`（日志和报告仓库系统）
  7. `view-settings`（设置）
- **替代方案**：曾考虑将“设置”做成全局弹窗，但图纸中明确将其列为独立的大模块（具有 AI 设置、Agent 策略设置、系统设置、其他设置等多级展开），故将其作为独立的全景工作区更为符合设计预期。

### 2. 视觉规范决策：纯正 WebUI-2 结构优先与皮肤色彩解耦
- **决策内容**：
  - 根节点 `dashboard-shell` 保持 `bg-[var(--theme-bg-stage)]`（Warm 模式为赤陶暖色 `#d4a088`，Notion 模式为柔灰白 `#f7f6f3`）。
  - `AgentCockpitView` 严格包裹在 `.agent-chat-layout`（`max-w-[940px] mx-auto`）中，采用奶油白大圆角卡片（`rounded-2xl`，漫射柔和暖色阴影）。
  - 底部输入交互舱严格按照 `chat-dock` 悬浮卡片样式重构（包含上下文标签过滤、快捷指令、大圆角输入框与发送按钮）。
  - Notion 皮肤切换只更改 CSS 变量字典中的色彩，绝不改变圆角大小和居中空间结构。
- **为什么不用 WebUI-1 的扁平拉伸**：用户明确指示“布局要和 WebUI_demo/2 一样”，因此 WebUI-2 的大圆角悬浮流是全系统的唯一布局基准。

### 3. 设置中心（SettingsView）架构决策
- **决策内容**：
  采用左侧次级竖排胶囊导航或顶部 Tab 栏，划分 4 大分类：
  - **系统设置 (System)**：
    - 界面皮肤选择卡片（暖色仪表盘【默认】 vs Notion 极简风）。
    - 运行服务模式（Live 生产网关 vs Mock 离线仿真）。
    - 语言设置（简体中文 / English）。
  - **AI 设置 (AI)**：
    - LLM 端点 (API Endpoint)、API Key、模型名称（DeepSeek-V3, Qwen-2.5, GPT-4o 等）。
    - 技能管理 (Skills Switch: BGP 路由巡检、Linux 防火墙加固、沙箱快照回滚)。
    - MCP 服务连接配置。
  - **Agent 策略设置 (Strategy)**：
    - 协同模式（双 Agent 自主协商 / 逐步向操作员确认）。
    - 安全风险阈值（高危必须审批 / 宽松模式）。
  - **其他设置 (Other)**：
    - 探活间隔、日志保留周期。
- **状态管理**：扩展 `settingsStore.ts`，并让 `themeStore` 与 `modeStore` 继续暴露核心状态并在系统设置中联动。

### 4. 模块化仪表盘（DashboardView）设计
- **决策内容**：
  遵循 `web前端页面.dio` 中对仪表盘的描述（“仪表盘上模块化的，默认拥有一些，配置后可添加仪表，支持代码自定义”）：
  - 预置默认指标组件：
    - 双 Agent 实时就绪状态卡片
    - 受管设备连通率与在线数（Cisco / Huawei / Linux）
    - 安全门禁待审批总数与今日拦截率
    - 实时指令与巡检执行吞吐率
  - 预留“添加仪表卡片”插槽与自定义组件注册机制。

### 5. 监控与流程整合（AgentMonitorView）设计
- **决策内容**：
  整合图纸中的 `流程界面`、`警告界面`、`人工修改，人工审核页面`：
  - 子 Tab 1【流程流水】：复用并增强 Temporal Saga 流水线执行追踪与步骤进度。
  - 子 Tab 2【警告事件】：聚合规则引擎触发的高危告警与阻断事件。
  - 子 Tab 3【人工审核】：待审批工单深度核查、指令预览、参数覆盖与人工核准/驳回。

## Risks / Trade-offs

- **[风险 1: 页面扩充至 7 个可能增加单页初始渲染开销]**
  → **缓解措施**：使用 Vue 3 的 `<KeepAlive>` 结合按需激活策略，子视图仅在首次被点击激活时挂载，离开后保持状态。
- **[风险 2: 皮肤切换时可能存在局域硬编码颜色失效]**
  → **缓解措施**：彻底清洗全局样式，所有背景色、文字色、阴影与边框全部绑定至 `tokens.css` 定义的 `--theme-*` 语义变量，确保两套皮肤热切换零瑕疵。

## Migration Plan

1. 更新 `src/frontend/src/assets/styles/tokens.css` 与 `main.css`，补齐 WebUI-2 的完整样式规则。
2. 重构 `CockpitSidebar.vue`（7 个 Tab、移除底部换肤/Mock 开关）。
3. 重构 `AgentCockpitView.vue`（940px 居中流、WebUI-2 卡片与浮动 Dock）。
4. 研发 `SettingsView.vue`（完成换肤、Mock模式及AI/策略配置集成）。
5. 研发 `DashboardView.vue`、`AgentMonitorView.vue`、`ConnectionConfigView.vue`、`AgentPermissionsView.vue`、`LogsReportsView.vue`。
6. 更新 `App.vue` 视图注册。
7. 执行 Vite 构建与全量类型检查，确保 0 报错。
