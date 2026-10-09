# Design

## Context

hzrukazeCockpit 后端已提供完备的 Agentless 运维适配底座、安全规则引擎、Temporal 长任务状态机以及 Web-PTY 实时防爆 WebSocket 终端网关（Part 1 ~ Part 5.2）。在原型阶段，`WebUI_demo/2` 验证了基于左侧可折叠轨道侧边栏与全景主舞台的“暖色仪表盘（Warm Dashboard）”交互与动效；`WebUI_demo/1` 验证了基于赤红点缀的“Notion 极简文档风”设计字典。

本设计定义如何在 `src/frontend/` 落地生产级 Vue 3 现代化前端座舱，打通与后端 API/SSE/WebSocket 通信，并实现两套皮肤无缝切换、六大业务工作视窗与 Mock/Live 双模驱动架构。

## Goals / Non-Goals

**Goals:**
- **统一桌面级座舱布局**：以 `WebUI_demo/2` 的现代化左侧折叠轨道磨砂侧边栏、弹簧药丸滑块（`nav-slider-pill`）和全景主舞台为基础骨架；
- **双皮肤零重构换肤**：支持以 Warm Dashboard（默认）与 Notion Minimalist 之间一键平滑换肤，两套皮肤共享完全一致的 DOM 结构与视窗切换逻辑；
- **全功能业务视窗矩阵**：完整构建 Agent 协同座舱、执行流与审批中心、设备与资产拓扑、Web-PTY 实时防爆终端、安全策略与沙箱演练、审计日志中心六大模块；
- **实时通信与终端防爆闭环**：基于 `@xterm/xterm` 深度打通 `/ws/v1/devices/{id}/terminal`，实现毫秒级命令交互、窗口自适应 (SIGWINCH)、Asciinema 录制指示及敲击回车瞬态的亮红拆弹横幅与 SIGINT 呈现；
- **双模架构 (Mock & Live)**：内置轻量模拟数据中心与本地回环长连接，支持开发人员在脱离后端 Docker 时开展高保真离线演示与动效微调，并在后端在线时一键切入真实联调。

**Non-Goals:**
- 不自研底层终端渲染器，统一采用成熟的 `@xterm/xterm` 生态；
- 不在前端做复杂的大模型本地推理，对话生成统一由后端 Agent 编排或前端 Mock 服务提供；
- 不修改既有后端持久化模型或业务状态机接口契约。

## Decisions

### 1. 技术栈选型：Vue 3 + Pinia + Vite + TailwindCSS
- **决策**：采用 Vue 3 (`<script setup>` Composition API) + TypeScript + Vite 5 + Pinia + TailwindCSS 3。
- **理由**：
  - `WebUI_demo/2` 中实现的丰富微动效（门禁卡片形变 Morphing、弹簧滑块位移、侧边栏自适应、脉冲打字波浪）在 Vue 3 的单文件组件 (SFC) 与过渡系统（`<Transition>` / `<TransitionGroup>`）中能以极简代码无损复刻；
  - Pinia 提供强类型的模块化 Store，对于管理 SSE 增量事件流与 WebSocket 全双工通道具备极高的可维护性与极低心智负担。
- **替代方案评估**：React 19 + Zustand。虽然生态同样成熟，但在处理复杂 DOM 微动效形变与轻量样式的敏捷度上略低于 Vue 3 SFC。

### 2. 多主题皮肤系统：CSS Variables Tokens 驱动
- **决策**：在 `tokens.css` 中定义基于 CSS Custom Properties 的设计字典，由根节点 `data-theme="warm" | "notion"` 统一控制全局主题：
  - `Warm Dashboard`：暖色赤陶大底 (`#d4a088`)、奶油白卡片 (`#faf8f5`)、青绿 (`#4a9d9a`)、金黄 (`#e8b86d`)、珊瑚红 (`#c17767`)、大圆角 (`20px`) 与柔和漫射阴影；
  - `Notion Minimalist`：极简浅灰大底 (`#f7f6f3`)、纯白卡片 (`#ffffff`)、微妙边框 (`#e5e7eb`)、标志赤红 (`#eb5757`)、小圆角 (`6px`) 与紧凑轻阴影。
- **理由**：
  - 避免在组件模板中散落大量 `isWarm ? 'bg-...' : 'bg-...'` 条件类名；
  - 切换主题时仅触发样式属性重计算，绝不触发 DOM 树重建或组件重新挂载，实现绝对平滑的零闪烁热切换。

### 3. 终端架构：xterm.js + Web-PTY 通信适配器
- **决策**：使用 `@xterm/xterm` 配合 `@xterm/addon-fit` 插件，封装 `terminal-ws.ts` 适配器。
- **通信协议设计**：
  - 二进制/文本击键直传：用户按键直接通过 WebSocket 发送至后端；
  - 结构化 JSON 控制帧：
    - 尺寸同步：窗口 resize 时发送 `{"type": "resize", "cols": N, "rows": M}`；
    - 心跳保持：每 30s 发送 `{"type": "ping"}`，后端响应 `{"type": "pong"}`；
  - 防爆拆弹呈现：当操作员在终端中输入命中规则的命令（如 `rm -rf /`）并按下回车，后端 `TerminalInterceptor` 会阻断命令并注入高危拆弹警示横幅（ANSI 红色转义序列）并注入 `SIGINT`；xterm.js 原生将其高亮渲染为亮红色醒目报警，无需前端做侵入式正则解析。

### 4. 双模驱动设计：MockService 与 Live Client 透明代理
- **决策**：在 API 调用层与长连接抽象层引入 `modeStore`：
  - 在 `Live 模式` 下，HTTP 请求直接穿透 Vite 代理至 `http://127.0.0.1:8000/api/v1`，WebSocket 直连 `ws://127.0.0.1:8000/ws/v1/devices/{id}/terminal`；
  - 在 `Mock 模式` 下，请求被前端 `mockService` 拦截并返回预置的高保真数据结构（包括仿真网络设备、典型安全规则、执行流节点及审计日志），终端使用本地回环仿真器，高危命令输入同样具备自动拆弹红字警告。

### 5. 后端协同：FastAPI CORS 中间件增强
- **决策**：在 `src/backend/app/main.py` 中挂载 `CORSMiddleware`，放行 `http://localhost:5173` 与 `http://127.0.0.1:5173`。
- **理由**：确保在前端开发阶段，无论是通过 Vite 开发服务器代理还是通过浏览器直接跨域访问后端，均能畅通无阻。

## Risks / Trade-offs

- **[风险 1] 终端 xterm.js 配色在不同皮肤下对比度不足**
  - **缓解策略**：终端内部控制台统一采用工业深色底（`#18181b` 或 `#1e1e1e`），外层外框、标题栏与控制条动态适应全局主题色（Warm 暖色边框 / Notion 浅灰边框），确保敲击字符的高对比度与阅读舒适性。
- **[风险 2] 长时间工作流下 SSE 连接被中间代理切断**
  - **缓解策略**：前端 `sse.ts` 封装具备自动重试机制；重连时自动先调用 `/api/v1/runs/{trace_id}` 恢复当前最新快照，再继续消费增量流，避免状态丢失。
- **[风险 3] 大量组件动效导致低性能设备掉帧**
  - **缓解策略**：优先采用 GPU 加速属性（`transform`, `opacity`）进行过渡动画，导航药丸位移采用 `top` / `height` 精准计算并在 `requestAnimationFrame` 中微调。

## Migration Plan

1. 在 `src/frontend/` 初始化现代化前端项目骨架及必要依赖；
2. 建立 Design Tokens 样式库及基础布局组件（侧边栏、主舞台外壳、主题/模式切换器）；
3. 建立数据层与状态存储（Pinia Stores, API Client, SSE, WebSocket, MockService）；
4. 依次实现六大核心功能视窗及其内部交互动效；
5. 在 `src/backend/app/main.py` 添加 CORS 跨域支持；
6. 运行类型检查、静态构建与全栈端到端测试联调。
