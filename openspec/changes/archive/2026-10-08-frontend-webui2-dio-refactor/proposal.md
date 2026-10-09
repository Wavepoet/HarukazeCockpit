# Proposal: Web 前端基于 WebUI-2 风格与 DIO 图纸全面重构

## Why

此前前端 HUD 实现混入了 WebUI-1 的扁平拉伸布局与中性灰硬边框，且将换肤与 Mock 模式切换按钮直接放置在侧边栏底部与首页，导致首页繁杂臃肿；更严重的是脱离了设计文档 `docs/diagrams/web前端页面.dio` 所规划的 7 大系统模块架构。

本次重构旨在：
1. 100% 还原 `WebUI_demo/2` 的纯正视觉风格与布局结构（赤陶色暖色舞台、260px 毛玻璃侧边栏、940px 居中流式卡片、悬浮输入舱 `chat-dock`、大圆角与漫射柔和阴影）。
2. 全面依据 `docs/diagrams/web前端页面.dio` 补全并结构化交付 7 大核心模块页面。
3. 增设专门的【设置中心】（SettingsView），将皮肤主题切换（暖色 WebUI-2 / 极简 WebUI-1）与 Mock/Live 模式切换完整移入【系统设置】子面板，还首页极致纯净与专注的 SRE 操作体验。

## What Changes

- **100% 贯彻 WebUI-2 布局与视觉规范**：
  - 舞台背景统一使用赤陶暖色基调（`#d4a088`，切换为 Notion 皮肤时保持相同大圆角浮动卡片与舞台结构，仅替换配色）。
  - 首页（Agent 操作界面）严格采用 WebUI-2 的 `max-w-[940px]` 居中布局，移除顶部硬边框横幅，采用纯正奶油白（`#faf8f5`）卡片与流式动效。
  - 底部输入交互舱严格按照 `chat-dock` 悬浮卡片样式重构（上下文标签过滤、快捷指令、大圆角输入框与发送按钮）。
- **根据 `web前端页面.dio` 建立 7 大顶级视图与二级架构**：
  - **仪表盘 (`DashboardView`)**：实现模块化仪表卡片体系（双 Agent 状态、设备健康度、待审批告警、实时速率等），支持模块化插槽与自定义仪表扩展。
  - **Agent 操作界面 (`AgentCockpitView`)**：与 Agent 沟通、意图下发、双 Agent 协同对话与安全门禁一键审批。
  - **Agent 监控界面 (`AgentMonitorView`)**：整合流程界面（Temporal 工作流流水线）、警告界面（规则阻断告警）、人工修改与审核页面。
  - **链接配置 (`ConnectionConfigView`)**：包含新建连接设备表、已连接设备表、测试设备连接（一键连通性测试）。
  - **Agent 权限设置界面 (`AgentPermissionsView`)**：展示 Agent 身份表、受管设备表、Agent-设备特权授权矩阵。
  - **日志和报告仓库系统 (`LogsReportsView`)**：实现日志仓库、报告仓库、检查器检查日志，配备 Tag 标签分类搜索体系。
  - **设置中心 (`SettingsView`)**：
    - **系统设置**：皮肤切换（默认 WebUI-2 暖色仪表盘 / WebUI-1 Notion 极简）、运行模式（Live 真实网关 / Mock 离线仿真）、界面语言偏好。
    - **AI 设置**：LLM API 接口配置（Endpoint、Key、Model）、Skills 技能管理开关、MCP 服务器配置。
    - **Agent 策略设置**：协同编排策略、自主反思深度、审批风险阈值。
    - **其他设置**：监控探针频率、告警级别等。
- **净化侧边栏与首页**：
  - 从 `CockpitSidebar` 和首页中彻底剥离换肤和 Mock 切换按钮，侧边栏导航完整对应 7 大模块，保留弹簧滑块（`nav-slider-pill`）、SRE 指挥官身份卡片与待办告警徽标。

## Capabilities

### New Capabilities
<!-- 无新增独立 Capability，全部收敛在 web-cockpit-frontend 架构演进中 -->

### Modified Capabilities
- `web-cockpit-frontend`: 修改需求规范以严格符合 WebUI-2 的布局与卡片规范、覆盖 `web前端页面.dio` 规定的 7 大模块页面结构，并要求将主题与模式切换收纳至设置中心。

## Impact

- **前端架构与路由/组件 (`src/frontend/`)**：
  - 重构 `src/frontend/src/App.vue` 与 `src/frontend/src/components/layout/CockpitSidebar.vue` 导航体系。
  - 重构 `src/frontend/src/views/AgentCockpitView.vue` 为标准的 WebUI-2 居中 940px 交互流。
  - 新增 `src/frontend/src/views/DashboardView.vue`。
  - 新增 `src/frontend/src/views/AgentMonitorView.vue`（整合原执行流与警告审核）。
  - 新增 `src/frontend/src/views/ConnectionConfigView.vue`（设备连接配置与测试）。
  - 新增 `src/frontend/src/views/AgentPermissionsView.vue`（Agent 权限矩阵）。
  - 新增 `src/frontend/src/views/LogsReportsView.vue`（日志与报告仓库、Tag 搜索）。
  - 新增 `src/frontend/src/views/SettingsView.vue`（包含系统、AI、策略与其他设置）。
- **样式体系 (`src/frontend/src/assets/styles/`)**：
  - 调整 `tokens.css` 与全局样式，确保默认皮肤精准还原 WebUI_demo/2，且 Notion 皮肤切换时完整保留 WebUI-2 布局与卡片圆角。
- **状态管理 (`src/frontend/src/stores/`)**：
  - 新增 `settingsStore.ts` 统一管理 AI、策略、语言及高级配置，原有 `themeStore` 与 `modeStore` 继续向设置中心供数。
