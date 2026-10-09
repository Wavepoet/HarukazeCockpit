# Tasks: Web 前端基于 WebUI-2 风格与 DIO 图纸全面重构

## 1. 样式规范与全局 Token 矫正 (WebUI-2 Foundation)

- [x] 1.1 精准校准 `src/frontend/src/assets/styles/tokens.css` 与 `main.css`，补齐 WebUI_demo/2 的完整暖色赤陶舞台（`--bg-warm: #d4a088`）、奶油白卡片（`#faf8f5`）、`--radius-2xl: 24px` 与漫射暖色阴影，确保 Notion 皮肤仅切换色彩调色板并完整继承 WebUI-2 布局与卡片圆角，运行 `npm run build` 验证样式无语法和打包错误

## 2. 侧边栏与主舞台结构重塑 (Sidebar & Shell Governance)

- [x] 2.1 重构 `src/frontend/src/components/layout/CockpitSidebar.vue`，实现 `web前端页面.dio` 规划的 7 大顶级导航项（仪表盘、Agent操作界面、Agent监控界面、链接配置、Agent权限设置、日志与报告仓库、设置），彻底剔除侧边栏底部的皮肤切换和 Mock 开关，保留纯粹的引擎状态与待办告警徽标，验证折叠/展开与弹簧滑块平滑滑动
- [x] 2.2 更新 `src/frontend/src/App.vue` 视图注册与动态加载逻辑，挂载 7 大顶级视图并保持 `<KeepAlive>` 状态缓存，验证 Tab 点击时组件无缝激活

## 3. 设置中心开发 (Settings Center & Control Isolation)

- [x] 3.1 创建 `src/frontend/src/stores/settingsStore.ts`，管理 AI 设置（API/Skills/MCP）、Agent 策略设置与通用系统配置，实现 LocalStorage 自动持久化，编写并在 store 中测试持久化读写
- [x] 3.2 研发 `src/frontend/src/views/SettingsView.vue`，实现 4 大分类子面板（系统设置、AI设置、Agent策略设置、其他设置），将皮肤选择器（默认 WebUI-2 暖色 / WebUI-1 Notion 极简）与服务模式选择器（Live / Mock）完整收纳并验证热切换功能

## 4. Agent 核心操作界面纯正还原 (WebUI-2 Agent Cockpit)

- [x] 4.1 彻底重构 `src/frontend/src/views/AgentCockpitView.vue`，严格采用 `max-w-[940px] mx-auto` 居中流式卡片架构，移除顶部多余硬边框横幅，还原 WebUI_demo/2 奶油白卡片与多 Agent 对话叙述流，验证消息渲染自适应居中
- [x] 4.2 还原底部 `chat-dock` 浮动输入舱，包含上下文标签过滤、快捷运维意图、圆角输入框与发送按钮，支持一键审批卡片原位形态演变，验证在 Warm/Notion 皮肤下的悬浮质感

## 5. DIO 关键业务视图扩建 (DIO Core Workspaces)

- [x] 5.1 研发 `src/frontend/src/views/DashboardView.vue`（仪表盘），实现模块化指标卡片（双 Agent 实时在线状态、设备连通率、待办审批数、指令速率），并预留可扩展仪表插槽，验证指标渲染正常
- [x] 5.2 研发 `src/frontend/src/views/AgentMonitorView.vue`（Agent监控界面），整合流程流（Temporal Saga 执行步骤）、警告流（安全阻断告警）与人工审核页面（参数查看与覆盖），验证子 Tab 切换流畅
- [x] 5.3 研发 `src/frontend/src/views/ConnectionConfigView.vue`（链接配置），实现新建连接设备表单、受管设备台账与一键连通性测试探针，验证探活反馈动效
- [x] 5.4 研发 `src/frontend/src/views/AgentPermissionsView.vue`（Agent权限设置界面），实现 Agent 身份矩阵、受管资产表以及细粒度命令特权授权矩阵，验证权限关系联动
- [x] 5.5 研发 `src/frontend/src/views/LogsReportsView.vue`（日志与报告仓库系统），实现日志仓库、报告仓库、检查器日志，并提供 Tag 标签搜索过滤，验证标签筛选功能

## 6. 构建验证与全链路联调 (Build & End-to-End Verification)

- [x] 6.1 执行 `npm run build`，确保 TypeScript 类型检查 100% 通过且 Vite 打包 0 警告 0 报错
- [x] 6.2 验证 7 大页面切换无跳变、设置中心换肤/Mock模式切换即时生效、首页彻底纯净且符合 WebUI_demo/2 交互体验，确认 OpenSpec 规范验证全部通过
