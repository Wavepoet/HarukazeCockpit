<template>
  <aside
    class="cockpit-sidebar relative flex flex-col h-full select-none z-30"
    :class="{ collapsed: isCollapsed, 'w-64': !isCollapsed, 'w-[76px]': isCollapsed }"
  >
    <!-- 1. 顶部品牌与Logo -->
    <div
      class="sidebar-brand relative flex items-center border-b border-[var(--theme-border)]"
      :class="isCollapsed ? 'justify-center p-4' : 'justify-between p-4'"
    >
      <div
        class="flex items-center gap-2.5 overflow-hidden cursor-pointer"
        :class="{ 'justify-center': isCollapsed }"
        title="HarukazeCockpit"
      >
        <div class="brand-logo-wrap w-7 h-7 flex-shrink-0 flex items-center justify-center">
          <svg viewBox="0 0 102.2 113.6" class="w-6 h-7" aria-label="Harukaze Logo">
            <g fill="var(--theme-logo-color)">
              <path
                d="M98.5,21.8C98.4,21.7,98.2,21.6,98.1,21.5C97.3,20.9,96.4,20.4,95.5,20.1C93.7,19.4,91.6,19.3,89.7,19.8L27.5,36.1L27.5,83.6L23.2,84.7L23.2,32.2L88.8,16.1L82.6,12.5L18.2,28.3L18.2,86L13.7,87.2L13.7,25.4L77.7,9.7L71.5,6L8.7,21.5L8.7,88C8,87.8,7.4,87.5,6.8,87.1C5.7,86.2,5,84.9,5,83.4L5,19L67.5,3.6L61.3,0L0,15.1L0,83.4C0,86.5,1.4,89.3,3.8,91.1C5.5,92.4,7.6,93.1,9.7,93.1C10.5,93.1,11.4,93,12.2,92.8L74.3,76.5L74.3,29L78.6,27.9L78.6,79.5L11,96.1L16.7,99.9L83.8,83.4L83.8,26.5L88.3,25.3L88.3,86.3L21.2,102.8L26.8,106.6L93.3,90.3L93.3,24.6C94,24.7,94.6,25,95.2,25.5C96.4,26.4,97.1,27.8,97.1,29.3L97.1,93.7L31.6,109.8L37.3,113.6L102.2,97.6L102.2,29.2C101.9,26.4,100.7,23.7,98.5,21.8ZM32.5,82.3L32.5,40L69.3,30.3L69.3,72.6L32.5,82.3Z"
              />
              <path
                transform="matrix(0.5544 0 0 0.5544 -115.11 -118.59)"
                stroke="var(--theme-logo-color)"
                stroke-width="0.149"
                d="M301.69 306.06Q301.69 295.91 301.69 285.75 301.69 285.75 301.69 285.75 313.64 282.64 325.58 279.54 325.58 310.29 325.58 341.04 313.64 344.14 301.69 347.25 301.69 337.1 301.69 326.94 299.39 327.53 297.1 328.13 297.1 338.29 297.1 348.44 285.16 351.54 273.2 354.65 273.2 323.9 273.2 293.15 285.16 290.04 297.1 286.94 297.1 297.1 297.1 307.25 299.39 306.65 301.69 306.06 301.69 306.06 301.69 306.06"
              />
            </g>
          </svg>
        </div>
        <div v-if="!isCollapsed" class="flex flex-col truncate">
          <span class="font-bold text-[15px] tracking-tight text-[var(--theme-text-title)] leading-tight">HarukazeCockpit</span>
          <span class="text-[10px] text-[var(--theme-text-muted)] font-mono">
            {{ themeLabel }}
          </span>
        </div>
      </div>

      <!-- 折叠切换把手按钮 -->
      <button
        @click="toggleCollapse"
        class="sidebar-toggle-btn flex items-center justify-center text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]"
        :class="{
          'w-7 h-7 rounded-lg hover:bg-[var(--theme-border-subtle)]': !isCollapsed,
          'collapsed-floating-toggle': isCollapsed
        }"
        :title="isCollapsed ? t('sidebar.expand') : t('sidebar.collapse')"
      >
        <svg
          class="w-3.5 h-3.5 transition-transform duration-300"
          :class="{ 'rotate-180': isCollapsed }"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
        >
          <polyline points="15 18 9 12 15 6"></polyline>
        </svg>
      </button>
    </div>

    <!-- 2. SRE 角色身份卡片 -->
    <div v-if="!isCollapsed" class="sidebar-profile p-3 mx-3 my-2 rounded-xl bg-[var(--theme-border-subtle)] flex items-center gap-3 cursor-default">
      <div class="relative w-8 h-8 rounded-lg bg-[var(--theme-primary-bg)] border border-[var(--theme-primary-border)] flex items-center justify-center font-bold text-xs text-[var(--theme-primary)]">
        SRE
        <span class="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-[var(--theme-success)] border-2 border-[var(--theme-bg-card)] status-dot-pulse"></span>
      </div>
      <div class="flex flex-col truncate text-xs">
        <span class="font-semibold text-[var(--theme-text-title)]">{{ t('sidebar.commander') }}</span>
        <span class="text-[var(--theme-text-muted)] font-mono truncate">sre-lead@cluster</span>
      </div>
    </div>

    <!-- 3. 垂直导航组 (8 大核心功能，带平滑弹簧药丸滑块与位移交互) -->
    <nav ref="navGroupRef" class="relative flex-1 px-2.5 py-2 flex flex-col gap-1 overflow-y-auto overflow-x-hidden">
      <!-- 弹簧滑块 -->
      <div
        class="nav-slider-pill"
        :style="{ top: `${sliderTop}px`, height: `${sliderHeight}px` }"
      ></div>

      <button
        v-for="item in navTabs"
        :key="item.id"
        :ref="(el) => setTabRef(item.id, el)"
        @click="selectTab(item.id)"
        class="nav-tab-btn relative z-10 w-full flex items-center py-2.5 rounded-xl text-xs font-medium text-left"
        :class="[
          activeTab === item.id ? 'active' : 'text-[var(--theme-text-body)]',
          isCollapsed ? 'justify-center px-0' : 'gap-3 px-3'
        ]"
        :title="isCollapsed ? item.label : undefined"
      >
        <span class="w-5 h-5 flex items-center justify-center flex-shrink-0 nav-icon">
          <component :is="item.icon" class="w-4 h-4" />
        </span>
        <span v-if="!isCollapsed" class="truncate flex-1 tracking-tight">{{ item.label }}</span>

        <!-- 待审批计数角标 -->
        <template v-if="!isCollapsed">
          <span
            v-if="item.id === 'view-monitor' && workflowStore.pendingApprovalsCount > 0"
            class="px-1.5 py-0.2 text-[10px] font-bold rounded-full bg-[var(--theme-danger)] text-white shadow-sm badge-count"
          >
            {{ workflowStore.pendingApprovalsCount }}
          </span>
        </template>
        <!-- 折叠态下的独立小红点 -->
        <span
          v-else-if="item.id === 'view-monitor' && workflowStore.pendingApprovalsCount > 0"
          class="absolute top-2 right-2 w-2 h-2 rounded-full bg-[var(--theme-danger)] status-dot-pulse"
        ></span>
      </button>
    </nav>

    <!-- 4. 侧边栏底部：仅保留纯净系统状态与告警待办 (无任何切换按钮杂质) -->
    <div
      v-if="!isCollapsed || workflowStore.pendingApprovalsCount > 0"
      class="p-3 border-t border-[var(--theme-border)] flex flex-col gap-2 overflow-hidden"
    >
      <!-- 引擎状态监控指示器 -->
      <div v-if="!isCollapsed" class="flex flex-col gap-1 text-[10px] text-[var(--theme-text-muted)] font-mono">
        <div class="flex items-center justify-between">
          <span>{{ settingsStore.agentMode === 'single' ? t('sidebar.status.unifiedAgent') : t('sidebar.status.dualAgent') }}</span>
          <span class="text-emerald-500 font-bold">
            {{ settingsStore.agentMode === 'single' ? t('sidebar.status.singleOnline') : t('sidebar.status.dualOnline') }}
          </span>
        </div>
        <div
          class="flex items-center justify-between p-2 -mx-1 rounded-xl border select-none shadow-sm transition-all"
          :class="modeStore.backendOnline ? 'bg-emerald-500/10 border-emerald-500/30' : 'bg-rose-500/10 border-rose-500/30'"
        >
          <div class="flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full" :class="modeStore.backendOnline ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'"></span>
            <span class="font-bold text-[11px]" :class="modeStore.backendOnline ? 'text-emerald-500' : 'text-rose-500'">
              {{ modeStore.backendOnline ? t('sidebar.status.live') : t('sidebar.status.offline') }}
            </span>
          </div>
          <span class="text-[9px] px-1.5 py-0.5 rounded font-mono font-bold text-white" :class="modeStore.backendOnline ? 'bg-emerald-500' : 'bg-rose-500'">
            {{ modeStore.backendOnline ? ':8000' : 'OFFLINE' }}
          </span>
        </div>
        <div class="flex items-center justify-between">
          <span>{{ t('sidebar.status.temporal') }}</span>
          <span class="text-emerald-500 font-mono font-semibold">:7233</span>
        </div>
      </div>

      <!-- 当前登录用户与注销 -->
      <div v-if="!isCollapsed" class="flex items-center justify-between p-2 rounded-xl bg-[var(--theme-border-subtle)] border border-[var(--theme-border)]">
        <div class="flex items-center gap-2 overflow-hidden">
          <div class="w-6 h-6 rounded-full bg-red-600/20 text-red-500 border border-red-500/30 flex items-center justify-center font-bold text-xs shrink-0">
            {{ (authStore.user?.username || "U")[0].toUpperCase() }}
          </div>
          <div class="flex flex-col truncate">
            <span class="text-xs font-semibold text-[var(--theme-text-title)] truncate">{{ authStore.user?.username || "User" }}</span>
            <span class="text-[9px] text-[var(--theme-text-muted)] font-mono uppercase">{{ authStore.user?.role || "operator" }}</span>
          </div>
        </div>
        <button
          @click="authStore.clearAuth()"
          class="p-1 rounded hover:bg-rose-500/20 text-stone-400 hover:text-rose-400 transition-colors"
          title="退出登录"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
        </button>
      </div>
      <div v-else class="flex justify-center">
        <button
          @click="authStore.clearAuth()"
          class="p-1.5 rounded-lg hover:bg-rose-500/20 text-stone-400 hover:text-rose-400 transition-colors"
          title="退出登录"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
        </button>
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick, watch, h } from "vue";
import { useThemeStore } from "../../stores/themeStore";
import { useModeStore } from "../../stores/modeStore";
import { useWorkflowStore } from "../../stores/workflowStore";
import { useSettingsStore } from "../../stores/settingsStore";
import { useAuthStore } from "../../stores/authStore";
import { useI18n } from "../../i18n";

const themeStore = useThemeStore();
const modeStore = useModeStore();
const workflowStore = useWorkflowStore();
const settingsStore = useSettingsStore();
const authStore = useAuthStore();
const { t } = useI18n();

const themeLabel = computed(() => {
  switch (themeStore.currentTheme) {
    case "warm":
      return "Warm";
    case "warm-dark":
      return "Warm Dark";
    case "hzrukaze":
      return "Harukaze";
    case "hzrukaze-dark":
      return "Harukaze Dark";
    case "pure-light":
      return "Pure Light";
    case "pure-dark":
      return "Pure Dark";
    case "blue-pink":
      return "Blue & Pink (MTF)";
    case "glassmorphism":
      return "Nocturne Glass";
    default:
      return "Warm";
  }
});

const props = defineProps<{
  modelValue: string;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", value: string): void;
}>();

const isCollapsed = ref(false);
const activeTab = ref(props.modelValue || "view-chat");

watch(() => props.modelValue, (newVal) => {
  if (newVal && newVal !== activeTab.value) {
    activeTab.value = newVal;
    updateSliderPill();
  }
});

// 弹簧滑块位置
const sliderTop = ref(8);
const sliderHeight = ref(38);
const navGroupRef = ref<HTMLElement | null>(null);
const tabElements = ref<Record<string, HTMLElement>>({});

function setTabRef(id: string, el: any) {
  if (el) tabElements.value[id] = el;
}

// 7 大顶级模块导航定义 (严格对照 web前端页面.dio，响应式支持多语言)
const navTabs = computed(() => [
  {
    id: "view-dashboard",
    label: t("sidebar.nav.dashboard"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("rect", { x: "3", y: "3", width: "7", height: "7", rx: "1.5" }),
        h("rect", { x: "14", y: "3", width: "7", height: "7", rx: "1.5" }),
        h("rect", { x: "14", y: "14", width: "7", height: "7", rx: "1.5" }),
        h("rect", { x: "3", y: "14", width: "7", height: "7", rx: "1.5" }),
      ]),
  },
  {
    id: "view-chat",
    label: t("sidebar.nav.chat"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M12 2a2 2 0 0 1 2 2v2h4a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4V4a2 2 0 0 1 2-2z" }),
        h("circle", { cx: "9", cy: "11", r: "1" }),
        h("circle", { cx: "15", cy: "11", r: "1" }),
        h("path", { d: "M9 15h6" }),
      ]),
  },
  {
    id: "view-monitor",
    label: t("sidebar.nav.monitor"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("circle", { cx: "18", cy: "6", r: "3" }),
        h("circle", { cx: "6", cy: "18", r: "3" }),
        h("path", { d: "M6 3v12" }),
        h("path", { d: "M18 9a9 9 0 0 1-9 9" }),
      ]),
  },
  {
    id: "view-connections",
    label: t("sidebar.nav.connections"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" }),
        h("path", { d: "M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" }),
      ]),
  },
  {
    id: "view-terminal",
    label: t("sidebar.nav.terminal"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("polyline", { points: "4 17 10 11 4 5" }),
        h("line", { x1: "12", y1: "19", x2: "20", y2: "19" }),
      ]),
  },
  {
    id: "view-permissions",
    label: t("sidebar.nav.permissions"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("rect", { x: "3", y: "11", width: "18", height: "11", rx: "2", ry: "2" }),
        h("path", { d: "M7 11V7a5 5 0 0 1 10 0v4" }),
      ]),
  },
  {
    id: "view-logs-reports",
    label: t("sidebar.nav.logsReports"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M4 19.5A2.5 2.5 0 0 1 6.5 17H20" }),
        h("path", { d: "M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" }),
        h("line", { x1: "8", y1: "6", x2: "16", y2: "6" }),
        h("line", { x1: "8", y1: "10", x2: "14", y2: "10" }),
      ]),
  },
  {
    id: "view-settings",
    label: t("sidebar.nav.settings"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("circle", { cx: "12", cy: "12", r: "3" }),
        h("path", { d: "M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" }),
      ]),
  },
]);

function selectTab(id: string) {
  activeTab.value = id;
  emit("update:modelValue", id);
  updateSliderPill();
}

function updateSliderPill() {
  nextTick(() => {
    const el = tabElements.value[activeTab.value];
    if (el) {
      sliderTop.value = el.offsetTop;
      sliderHeight.value = el.offsetHeight;
    }
  });
}

function toggleCollapse() {
  isCollapsed.value = !isCollapsed.value;
  setTimeout(updateSliderPill, 340);
}

// 响应小屏幕自动折叠
onMounted(() => {
  if (window.innerWidth <= 1024) {
    isCollapsed.value = true;
  }
  window.addEventListener("resize", () => {
    if (window.innerWidth <= 1024) {
      isCollapsed.value = true;
    }
    updateSliderPill();
  });
  setTimeout(updateSliderPill, 100);
});
</script>
