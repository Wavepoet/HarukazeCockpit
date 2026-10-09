# Tasks

## 1. 前端工程底座与 Design Tokens 设计系统

- [x] 1.1 在 `src/frontend/` 初始化 Vue 3 + TypeScript + Vite + TailwindCSS 基础配置文件（`package.json`, `vite.config.ts`, `tsconfig.json`, `tailwind.config.js`, `postcss.config.js`），并执行 `npm install` 验证依赖解析与安装成功
- [x] 1.2 编写 `src/frontend/src/assets/styles/tokens.css`，定义 Warm Dashboard（`[data-theme="warm"]`）与 Notion Minimalist（`[data-theme="notion"]`）双皮肤的 CSS 变量字典，验证在 HTML 注入不同属性时颜色变量正常映射
- [x] 1.3 创建 `themeStore.ts` 管理主题状态持久化，并在根节点动态响应 `data-theme` 属性切换

## 2. 数据传输层、Mock 驱动与 Pinia 状态中心

- [x] 2.1 编写 `src/frontend/src/stores/modeStore.ts` 管理 `isMockMode` 运行模式，支持手动切换与后端连通性探针探测
- [x] 2.2 编写 `src/frontend/src/services/mockData.ts` 提供高保真离线 Mock 数据（受管多厂商设备、规则列表、工作流步骤流水、审计日志流水）
- [x] 2.3 编写 `src/frontend/src/api/client.ts` 封装统一 REST API 客户端，在 Live 模式下请求 `/api/v1`，在 Mock 模式下无缝由 Mock 服务响应
- [x] 2.4 编写 `src/frontend/src/api/sse.ts` 封装任务进度事件流监听，在 Live 模式下连接 `/api/v1/runs/{trace_id}/events`，在 Mock 模式下模拟增量事件派发
- [x] 2.5 编写 `src/frontend/src/api/terminal-ws.ts` 封装终端连接抽象类，在 Live 模式下连接 `/ws/v1/devices/{id}/terminal` 并处理 ping/resize 帧，在 Mock 模式下提供本地回环响应与高危指令模拟拆弹
- [x] 2.6 创建领域 Pinia Stores（`deviceStore.ts`, `workflowStore.ts`, `ruleStore.ts`, `chatStore.ts`, `terminalStore.ts`, `auditStore.ts`）并验证各 Store 动作能正确触发数据更新

## 3. 座舱外壳、轨道侧边栏与弹簧滑块导航

- [x] 3.1 编写 `src/frontend/src/components/layout/CockpitSidebar.vue`，实现左侧桌面级折叠轨道侧边栏，包含品牌 Logo、SRE 角色卡片、系统引擎状态指示与待审批动态徽标
- [x] 3.2 实现 6 大工作视窗的垂直导航 Tab，并集成 `260ms` 弹簧平滑吸附药丸滑块（`nav-slider-pill`），验证点击切换时滑块无缝定位且视窗流畅切换
- [x] 3.3 实现侧边栏智能折叠逻辑（视口 `<= 1024px` 自动折叠为 `76px` 极简轨道，支持点击把手手动覆盖，折叠态弹出浮动 Tooltip）
- [x] 3.4 在侧边栏底部集成多主题切换按钮（Warm ⇄ Notion）与运行模式切换药丸（Live ⇄ Mock），验证点击切换时界面色彩秒级平滑过渡且布局零跳动

## 4. 核心视窗开发：Agent 协同座舱与执行流审批中心

- [x] 4.1 编写 `src/frontend/src/views/AgentCockpitView.vue`，实现自然语言意图输入 Dock、快捷指令标签、波浪打字思考指示器及双 Agent 专业响应卡片（网络专家 / 主机专家）
- [x] 4.2 在 Agent 座舱实现生产安全阻断门禁平滑形变卡片（`Gate Morphing` 动效），验证点击“核准并放行”或“驳回变更”时卡片丝滑过渡为青绿成功态或珊瑚红阻断态，并与侧边栏待审批徽标动态联动消退
- [x] 4.3 编写 `src/frontend/src/views/RunsApprovalView.vue`，实现 Temporal Saga 多节点时序时间轴（快照比对 -> 规则检测 -> 人工审批 -> 设备下发 -> 逆向补偿）及动态点亮动效
- [x] 4.4 在执行流视窗实现待审批工单卡片列表、耗时计时器、放行/驳回信号投递及操作员前置确认的级联回滚确认模态框，并通过 SSE 事件监听实时驱动节点步进

## 5. 核心视窗开发：设备资产拓扑与 Web-PTY 实时防爆终端

- [x] 5.1 编写 `src/frontend/src/views/AssetInventoryView.vue`，实现受管多厂商设备网格卡片（Linux, Cisco, Huawei, Arista），展示环形健康度仪表盘、BGP 会话状态及一键连通性探测功能
- [x] 5.2 在设备资产视窗实现巡检快照命令集 (`InspectionCommandSet`) 触发与 SHA-256 差异比对抽屉，验证快照采集与指纹核验交互
- [x] 5.3 编写 `src/frontend/src/views/WebPtyTerminalView.vue`，深度集成 `@xterm/xterm` 与 `@xterm/addon-fit`，实现全双工低延迟输入流、自适应窗口 Resize (SIGWINCH) 及 Asciinema 录制中脉冲红点
- [x] 5.4 验证 Web-PTY 终端防爆拆弹机制：在终端中输入 `rm -rf /` 或 `write erase` 按下回车，验证终端收到服务器注入的亮红高危拆弹警示横幅与 SIGINT 中断，且命令被就地阻断

## 6. 核心视窗开发：安全策略控制台与审计日志存证中心

- [x] 6.1 编写 `src/frontend/src/views/SecurityRulesView.vue`，实现安全规则全生命周期管理表格（支持代码/命令规则、风险等级筛选、规则增删改查）
- [x] 6.2 在安全规则视窗实现 DB 与 YAML 双向热重载同步按键（`POST /api/v1/rules/sync`），展示同步数量提示
- [x] 6.3 在安全规则视窗实现零副作用沙箱演练控制台 (`DryRunService` 仿真演练测试台)，支持输入多行候选命令并即时展示综合仲裁判定（`ALLOW` / `REQUIRE_APPROVAL` / `BLOCK`）及匹配规则元数据
- [x] 6.4 编写 `src/frontend/src/views/AuditLogsView.vue`，展示操作命令审计流水、高危阻断事件快速过滤、Asciinema 会话录音列表与 SHA-256 存证哈希核验抽屉

## 7. 后端跨域协同与全栈联调验证

- [x] 7.1 在 `src/backend/app/main.py` 添加 `CORSMiddleware` 跨域配置，允许前端 Vite 开发服务器（`http://localhost:5173`）正常跨域请求，并执行 `uv run pytest` 确保既有 101 项测试套件 100% 通过
- [x] 7.2 执行 `cd src/frontend && npm run build`，验证 TypeScript 静态类型编译通过且 Vite 生产打包零报错
- [x] 7.3 进行浏览器端到端交互验收：验证 Warm/Notion 双皮肤切换无畸变、Live/Mock 双模正常切换、Web-PTY 终端全双工与拆弹告警、门禁审批动态形变及执行流时序图联动正常
