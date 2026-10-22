# Tasks

## 1. 侧边栏结构精简与重构

- [x] 1.1 从 `CockpitSidebar.vue` 中删除静态 SRE 角色身份卡片（`sidebar-profile`）及 `sidebar.commander` 引用，验证导航栏直连 Brand Logo 且高度计算平稳
- [x] 1.2 从 `main.css` 中清理已废弃的 `.sidebar-profile` 悬浮样式，验证无遗留样式冗余

## 2. 夜航玻璃拟态导航与卡片错位修复

- [x] 2.1 在 `main.css` 中为 `[data-theme="glassmorphism"]` 增加针对 `.nav-tab-btn`、`.settings-tab-btn` 与 `.sidebar-toggle-btn` 的样式重置规则（去除全局 button 强制注入的背景、边框与阴影），验证按钮自身透明干净
- [x] 2.2 验证夜航玻璃拟态下切换侧边栏选项和设置分类时，弹簧药丸滑块（`nav-slider-pill` / `settings-slider-pill`）单框精准贴合，悬停位移无双框脱节
- [x] 2.3 调整 `main.css` 中 `[data-theme="glassmorphism"] .bg-[var(--theme-bg-card)]` 和 `.interactive-card` 的过渡属性，移除带有 `!important` 的 `transition: transform`，验证路由视图进场（`warmViewEntrance`）时卡片无瞬时抖动与坐标竞态错位

## 3. 夜航玻璃拟态渲染性能与掉帧优化

- [x] 3.1 改造夜航背景层架构：移除 `background-attachment: fixed`，改用带有硬件加速合成属性（`transform: translateZ(0)` / 图层隔离）的固定底层，验证深墨色径向渐变完整透射且滚动时 GPU Tile 缓存不失效
- [x] 3.2 移除 `main.css` 中高计算开销的全屏 `feTurbulence` SVG 动态噪点滤镜层，解除渲染合成线程的公式计算压力
- [x] 3.3 收敛毛玻璃模糊半径至高效的 12px ~ 14px，并在嵌套子卡片（`.bg-[var(--theme-bg-card-secondary)]`）上严格禁用多层叠加模糊，验证各页面滚动帧率达到流畅 60 FPS

## 4. 前端构建与全主题兼容性验证

- [x] 4.1 在 `src/frontend` 运行 `npm run build`，确保 TypeScript 类型检查与 Vite 打包零错误
- [x] 4.2 验证多主题切换（Warm、Harukaze、Pure Light/Dark、Glassmorphism）、侧边栏折叠展开交互以及 8 大工作区页面排版完全正常
