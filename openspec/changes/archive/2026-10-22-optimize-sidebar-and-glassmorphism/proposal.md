# Proposal: 优化侧边栏布局与夜航玻璃拟态皮肤体验

## Why

1. **侧边栏结构冗余**：当前侧边栏顶部包含一个静态占位的 SRE 身份卡片（显示“运维管理员 / sre-lead@cluster”）。随着系统已实现真实的账号登录与角色鉴权（底部已有实时的当前用户身份卡片与退出登录入口），顶部的静态卡片不仅占用宝贵的垂直导航空间，而且在侧边栏折叠/展开时因 DOM 变动导致布局抖动，需要彻底移除。
2. **夜航玻璃拟态下按钮与滑块严重错位**：夜航玻璃拟态主题中，全局 CSS 规则强制为所有 `<button>` 赋予了带有 `!important` 的背景和边框，而侧边栏和系统设置的导航项本身也是按钮。在弹簧滑块（`nav-slider-pill` / `settings-slider-pill`）滑至当前选项时，按钮自身的边框与滑块边框叠加产生了双重错位框；再加上按钮悬停时的 `translateX(4px)` 微位移特效，导致按钮边框脱节横移，形成严重的视觉错位。
3. **夜航玻璃拟态卡顿与掉帧**：夜航皮肤使用了 `background-attachment: fixed`、全屏动态 SVG 噪点滤镜（`feTurbulence`）以及全量卡片无差别的高模糊度 `backdrop-filter: blur(20px)`，导致浏览器无法复用 GPU Tile 缓存，在页面切换、弹窗打开和滚动时产生明显的掉帧与卡顿。

## What Changes

1. **移除侧边栏静态“运维管理员”卡片**：
   - 从 `CockpitSidebar.vue` 中删除顶部的 `sidebar-profile` 静态角色卡片（移除 `sidebar.commander` 引用），使导航选项直通品牌 Logo 区域。
   - 清理 `main.css` 中废弃的 `.sidebar-profile` 微浮动动画样式。
   - 依赖侧边栏底部现有的真实登录用户卡片展示用户账号、角色和登出操作。

2. **修复夜航玻璃拟态导航与交互控件错位**：
   - 精确排除导航按钮（`.nav-tab-btn`、`.settings-tab-btn`）及侧边栏展开/折叠把手（`.sidebar-toggle-btn`），移除其被全局按钮注入的强制背景与边框。
   - 保留激活项唯一的金黄色弹簧滑块（`nav-slider-pill` 与 `settings-slider-pill`），确保指示框平滑移动且不产生双重叠框与横向脱节。
   - 移除卡片与面板上无差别的 `transition: transform ... !important` 强覆盖，消除与主视图进场关键帧动画（`warmViewEntrance`）的坐标竞态冲突，避免切换页面时的瞬间抖动。

3. **优化夜航玻璃拟态渲染性能（消除卡顿）**：
   - 废除 `background-attachment: fixed`，改用独立的硬件加速全景固定底图层（`transform: translateZ(0)` 或图层隔离），恢复 GPU 合成渲染管线。
   - 移除全屏 `feTurbulence` SVG 动态噪点滤镜层，解除主合成线程的计算阻塞。
   - 收敛 `backdrop-filter` 作用域，合理调整模糊半径至高效的 12px ~ 14px，并在嵌套容器上严格禁用多层叠加模糊，确保滚动和切换维持流畅的 60 FPS。

## Capabilities

### New Capabilities
*(None)*

### Modified Capabilities
- `web-cockpit-frontend`: 更新侧边栏导航布局规范（移除静态 SRE 卡片并规范导航与真实用户状态展示）及夜航玻璃拟态皮肤的样式渲染与性能规范（排除导航项全局边框、消除动画竞态、消除 fixed 重绘瓶颈与滤镜开销）。

## Impact

- **前端组件**：`src/frontend/src/components/layout/CockpitSidebar.vue`（移除静态卡片）、`src/frontend/src/views/SettingsView.vue`（确认分类滑块无污染）。
- **样式表**：`src/frontend/src/assets/styles/main.css`（调整 glassmorphism 相关规则、背景合成层与按钮排除规则）。
- **视觉与交互**：侧边栏更简洁紧凑，夜航玻璃拟态下切换页面与悬停导航完全贴合、无错位撕裂，界面滚动与动效切换流畅丝滑。
