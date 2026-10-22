# Design: 优化侧边栏布局与夜航玻璃拟态渲染性能

## Context

详见 `proposal.md`。当前系统前端由 Vue 3 + Tailwind CSS + Pinia 构建。侧边栏包含顶部品牌区、SRE 占位卡片、导航项列表及底部用户与引擎监控区；夜航玻璃拟态皮肤（`[data-theme="glassmorphism"]`）在 `main.css` 中注入了全局样式规则。

## Goals / Non-Goals

**Goals:**
- 从 `CockpitSidebar.vue` 彻底移除静态 SRE 角色卡片（“运维管理员”），规范化侧边栏空间分配。
- 修复夜航玻璃拟态下全局 `button` 样式污染导致的导航按钮双重边框、与弹簧滑块（`nav-slider-pill` / `settings-slider-pill`）错位脱节的问题。
- 消除卡片 `transition: transform` 与路由进场关键帧动画（`warmViewEntrance`）的坐标冲突，消除页面切换瞬间的抖动。
- 优化夜航玻璃拟态下的 GPU 渲染管线，消除 `background-attachment: fixed` 带来的全视口重绘惩罚与全屏 SVG 噪点计算阻塞，确保交互与滚动达到流畅 60 FPS。

**Non-Goals:**
- 不修改后端用户鉴权、Token 或 API 逻辑。
- 不变更系统现有的 8 个功能模块路由定义与页面组织架构。
- 不改变暖色（`warm`）、Harukaze（`hzrukaze`）等其他主题的配色与行为。

## Decisions

### 1. 彻底移除静态 SRE 卡片而不是通过 CSS 隐藏
- **决策**：直接从 `CockpitSidebar.vue` 模板中删除 `sidebar-profile` 结构及 `sidebar.commander` 引用，同时清理 `main.css` 中的对应样式。
- **理由**：底部已有真实的登录用户卡片（`authStore.user`）与退出登录入口，保留顶部静态卡片不仅认知混淆，而且其原先在折叠时的 `v-if="!isCollapsed"` 插入和移除会导致导航列表高度瞬态变化，删除能让侧边栏几何结构保持绝对稳定。
- **备选考量**：曾考虑改为显示真实用户名，但底部已经有完整且带登出操作的用户卡片，顶部直连 Brand Logo 更加符合现代现代化工作台设计语言。

### 2. 精确排除导航按钮与微交互按钮的全局边框
- **决策**：在 `main.css` 中，为 `[data-theme="glassmorphism"]` 增加针对 `.nav-tab-btn`、`.settings-tab-btn`、`.sidebar-toggle-btn` 等无边框导航控件的重置规则：
  ```css
  [data-theme="glassmorphism"] :is(.nav-tab-btn, .settings-tab-btn, .sidebar-toggle-btn) {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
  }
  ```
- **理由**：导航项的激活状态由 `.nav-slider-pill`（金黄高亮边框和半透明微光）独立承担。全局 button 注入的边框是产生“双重框”和悬停“4px 位移脱节”的直接根因，重置后滑块与选项完美贴合。

### 3. 解耦卡片 transform 强过渡，避免动画竞态
- **决策**：在 `main.css` 中，移除 `[data-theme="glassmorphism"] .bg-[var(--theme-bg-card)]` 上的 `transition: transform ... !important` 强覆盖，仅在 `:hover` 时保留必要微位移动效，或限定为 `transform 200ms ease` 且不打 `!important`。
- **理由**：当页面通过 `<Transition name="warm-view">` 进入时，`@keyframes warmViewEntrance` 正在将内容从 `translateY(14px)` 驱动到 `translateY(0)`。强行 `!important` 的 transform transition 会干扰关键帧计算，导致卡片在进入时闪烁抖动。

### 4. GPU 硬件加速图层分离与消除全屏重绘
- **决策**：
  1. 移除 `[data-theme="glassmorphism"] html, body` 上的 `background-attachment: fixed`。
  2. 使用独立的固定背景图层（`body::before`），赋予 `position: fixed; inset: 0; z-index: -1; transform: translateZ(0); pointer-events: none;`，让径向渐变背景由 GPU 单独缓存为只读图层。
  3. 移除动态 `feTurbulence` 全屏 SVG 滤镜，消除逐帧全屏噪点公式计算对 CPU/GPU 合成线程的占用。
  4. 收敛毛玻璃模糊半径从 `blur(20px)` 调整至现代轻量的 `blur(12px)` ~ `blur(14px)`，在嵌套卡片上显式声明 `backdrop-filter: none !important`。
- **理由**：Blink/WebKit 内核在 `background-attachment: fixed` 下会禁用 Tile 缓存，滚动和页面切换必须每帧重绘整个视口；移除后可实现零重绘平滑滚动。

## Risks / Trade-offs

- **[风险] 移除 SVG 噪点后质感变化**
  - **缓解措施**：夜航拟态的核心质感来源于深墨色渐变光斑、微白通透玻璃与香槟金点缀，移除高耗能的微噪点后视觉更通透纯净，大幅提升了文字可读性与操作帧率。
- **[风险] 按钮排除规则是否会遗漏其他图标按钮**
  - **缓解措施**：通过选择器统一重置常见的轻量按钮类名，并在各页面（终端、设置、对话流）验证按钮视觉一致性。
