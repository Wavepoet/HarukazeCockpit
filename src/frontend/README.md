# HarukazeCockpit Frontend

HarukazeCockpit 智能运维驾驶舱与多 Agent 协同编排平台 Web 前端工程。

基于 **Vue 3**、**TypeScript**、**Vite** 与 **TailwindCSS** 构建，集成 **xterm.js Web-PTY** 真实终端仿真、**Pinia** 全局状态总线与动态响应式座舱 HUD 交互。

---

## 目录分层架构

```text
src/frontend/
├── src/
│   ├── api/          # 后端 REST API 与 WebSocket/SSE 通讯客户端
│   │   ├── client.ts         # Axios/Fetch 封装与 API 统一调用 (含 collectors 模板拉取)
│   │   ├── sse.ts            # Server-Sent Events 流式事件订阅
│   │   └── terminal-ws.ts    # Web-PTY WebSocket 双向终端通道
│   ├── assets/       # 样式与静态资源 (Tailwind 主题与 CSS 变量)
│   ├── components/   # 通用 UI 组件 (布局骨架、侧边栏、状态徽章、模态框)
│   ├── stores/       # Pinia 状态管理模块 (资产、工作流、规则、审计、终端、主题等)
│   ├── types/        # TypeScript 类型定义契约 (models.ts, collector 结构等)
│   ├── views/        # 核心业务视图座舱
│   │   ├── DashboardView.vue         # 运维全局大屏与关键指标
│   │   ├── AssetInventoryView.vue    # 设备资产管理与状态查看
│   │   ├── ConnectionConfigView.vue  # 设备连接抽屉与采集器模板实时动态预览
│   │   ├── WebPtyTerminalView.vue    # xterm.js Web 终端直连
│   │   ├── AgentCockpitView.vue      # 多 Agent 协同编排与任务流
│   │   ├── SecurityRulesView.vue     # 安全规则行内编辑与双模同步
│   │   ├── RunsApprovalView.vue      # Saga 审批流与人工核验
│   │   └── AuditLogsView.vue         # 实时拦截与审计日志追踪
│   ├── App.vue       # 顶层根组件
│   └── main.py / main.ts # 应用挂载入口
├── package.json      # NPM 依赖与执行脚本
├── tailwind.config.js# Tailwind 样式与主题调色板配置
├── vite.config.ts    # Vite 打包配置与代理规则
└── README.md         # 前端工程说明文档
```

---

## 核心特性

1. **视觉座舱 HUD 规范**
   - 遵循以 `#bc0000` 为基准的多梯度红色阶状态指示（冷调品红/基准赤红/安全翡翠绿/高危警示红）。
   - 纯黑白灰专业运维底色，消除长期监视的视觉疲劳。
2. **纯文件驱动采集器模板动态联动**
   - 在设备连接抽屉（`ConnectionConfigView.vue`）中，自动从后端 `/api/v1/collectors` 动态拉取当前声明式巡检模板列表。
   - 选中模板时即刻渲染等宽代码视图，直观展示完整巡检命令序列、单命令超时时间与关键阻断徽章。
3. **双模式自愈无感切换 (Mock / Live)**
   - 支持开箱即用的前端全虚拟环回演示模式与真实直连 PostgreSQL + 硬件设备模式。

---

## 本地启动与构建

### 1. 安装依赖
```bash
# 进入前端目录
cd src/frontend

# 安装 node 依赖
npm install
```

### 2. 本地开发服务器启动
```bash
npm run dev
```
启动后默认在 `http://localhost:5173` 监听，自动热重载 (HMR)。

### 3. 类型检查与生产打包
```bash
npm run build
```
执行 `vue-tsc -b` 严格类型核验并调用 `vite build` 产出静态资源至 `dist/` 目录。
