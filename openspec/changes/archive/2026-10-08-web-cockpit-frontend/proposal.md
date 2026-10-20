# Proposal

## Why

HarukazeCockpit 已在后端交付了全链路 Agentless 适配、规则引擎、Temporal Saga 工作流、实时 Web-PTY 拆弹网关及统一 REST/SSE API（Part 1 ~ Part 5.2），并在 `WebUI_demo/` 中完成了高保真界面与动效原型。然而目前 `src/frontend/` 仍为空脚手架，缺乏生产级现代化 Web 交互工程，无法为 SRE 运维人员提供端到端可视化操控、人机协同审批闭环与防爆终端体验。

本变更启动并实现 **Part 6: Web 驾驶舱前端 HUD (Cockpit Frontend)**，基于 Vue 3 + TypeScript + Vite + TailwindCSS 构建完整的生产级前端座舱，打通与后端 API、SSE 及 WebSocket 的实时联调，并集成内置 Mock 模式与多皮肤无缝换肤能力。

## What Changes

- **工程构建与架构底座**：在 `src/frontend/` 搭建 Vue 3 (Composition API + `<script setup>`) + Vite + Pinia + TailwindCSS + TypeScript 现代化工程体系；
- **现代化座舱外壳与布局**：完整继承 `WebUI_demo/2` 的桌面级磨砂可收缩轨道侧边栏（`cockpit-sidebar`）、260ms 平滑吸附弹簧药丸滑块（`nav-slider-pill`）与全景主舞台视窗切换体系；
- **双皮肤无缝切换系统 (Dual Skin System)**：
  - 默认皮肤：`WebUI_demo/2` 暖色仪表盘（Warm Dashboard，赤陶底色 + 奶油白卡片 + 珊瑚红/青绿/金黄点缀）；
  - 备用皮肤：`WebUI_demo/1` Notion 极简文档风（Notion Minimalist，浅灰底色 + 微妙边框 + 品牌标志赤红点缀）；
  - 两套皮肤严格保持相同的布局结构与微动效，通过 CSS Variables 与 Theme Tokens 一键平滑切换；
- **六大完整业务视窗矩阵**：
  - **视窗 1：Agent 协同座舱 (`AgentCockpitView`)**：双 Agent 专业身份响应流（网络专家 / 主机专家）、沙箱预检代码块、生产安全阻断门禁平滑形变卡片（一键核准放行/驳回阻断）；
  - **视窗 2：执行流与审批中心 (`RunsApprovalView`)**：Temporal Saga 流水线可视化多节点时序图、待审批工单队列、操作员前置确认的级联回滚、SSE 增量广播实时点亮；
  - **视窗 3：设备与资产拓扑 (`AssetInventoryView`)**：多厂商设备清单（Linux, Cisco IOS, Huawei VRP, Arista EOS）、在线连通性探测、巡检快照命令集 (`InspectionCommandSet`) 触发与差异对比；
  - **视窗 4：Web-PTY 实时交互终端 (`WebPtyTerminalView`)**：集成 `@xterm/xterm`，支持全双工低延迟输入、窗口 Resize (SIGWINCH)、Asciinema 录制指示，以及敲击回车瞬态的**高危命令亮红拆弹横幅与 SIGINT 呈现**；
  - **视窗 5：安全策略与沙箱演练 (`SecurityRulesView`)**：安全规则全生命周期管理（CRUD、风险等级分级）、DB/YAML 双模热重载同步、零副作用离线沙箱演练测试台 (`DryRunService`)；
  - **视窗 6：审计日志与存证中心 (`AuditLogsView`)**：操作流水检索、阻断事件回溯、Asciinema 会话录制回放与 SHA-256 哈希存证校验；
- **Mock / Live 双模切换引擎**：
  - 内置轻量模拟生成器与本地回环长连接，支持一键在 Live 模式（直连真实后端）与 Mock 模式（离线演示与动效微调）间无缝切换；
- **后端跨域协同**：
  - 在 `src/backend/app/main.py` 配置 `CORSMiddleware`，支持前端 Vite 开发服务器跨域交互。

## Capabilities

### New Capabilities
- `web-cockpit-frontend`: 提供基于 Vue 3 的智能运维驾驶舱前端工程，涵盖双皮肤设计系统、六大核心工作视窗、双模数据驱动（Live/Mock）、SSE 执行流监听及全双工防爆交互终端集成。

### Modified Capabilities
<!-- 无现有主规范行为契约变更，保持向后兼容 -->

## Impact

- **新增代码空间**：`src/frontend/`（Vue 3 工程、组件、Pinia Stores、API 客户端、样式字典、Mock 数据服务）；
- **后端代码微调**：`src/backend/app/main.py` 添加 CORS 跨域中间件支持；
- **无破坏性变更 (Non-breaking)**：不修改任何既有 API 协议或数据持久化结构，后端 101 项测试套件保持 100% 绿灯。
