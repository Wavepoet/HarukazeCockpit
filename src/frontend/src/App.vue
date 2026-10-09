<template>
  <div class="flex w-screen h-screen overflow-hidden bg-[var(--theme-bg-stage)] text-[var(--theme-text-body)]">
    <!-- 左侧可折叠磨砂轨道侧边栏 (严格对照 dio 7 大导航) -->
    <CockpitSidebar v-model="currentView" />

    <!-- 右侧全景主舞台工作区 (WebUI-2 风格舞台) -->
    <main class="cockpit-stage min-w-0">
      <div class="h-full w-full overflow-hidden">
        <Transition name="warm-view" mode="out-in">
          <component :is="activeComponent" :key="currentView" class="view-panel" />
        </Transition>
      </div>
    </main>

    <!-- 全局运行模式即时反馈浮动 Toast -->
    <Transition name="fade">
      <div
        v-if="modeToastMsg"
        class="fixed top-5 right-5 z-50 flex items-center gap-3 px-5 py-3 rounded-2xl text-xs font-semibold shadow-2xl border backdrop-blur-md animate-decision-pop"
        :class="modeStore.isMockMode ? 'bg-[var(--theme-accent-bg)] border-[var(--theme-accent-border)] text-[var(--theme-accent)]' : 'bg-[var(--theme-primary-bg)] border-[var(--theme-primary-border)] text-[var(--theme-primary)]'"
      >
        <span class="w-2.5 h-2.5 rounded-full" :class="modeStore.isMockMode ? 'bg-[var(--theme-accent)]' : 'bg-[var(--theme-primary)] animate-ping'"></span>
        <span>{{ modeToastMsg }}</span>
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from "vue";
import CockpitSidebar from "./components/layout/CockpitSidebar.vue";
import DashboardView from "./views/DashboardView.vue";
import AgentCockpitView from "./views/AgentCockpitView.vue";
import AgentMonitorView from "./views/AgentMonitorView.vue";
import ConnectionConfigView from "./views/ConnectionConfigView.vue";
import AgentPermissionsView from "./views/AgentPermissionsView.vue";
import LogsReportsView from "./views/LogsReportsView.vue";
import SettingsView from "./views/SettingsView.vue";
import WebPtyTerminalView from "./views/WebPtyTerminalView.vue";
import { provide } from "vue";
import { useModeStore } from "./stores/modeStore";

const modeStore = useModeStore();
const currentView = ref("view-chat");
const modeToastMsg = ref("");
let modeToastTimer: number | null = null;

watch(
  () => modeStore.isMockMode,
  (isMock) => {
    modeToastMsg.value = isMock
      ? "已切换为【MOCK 离线仿真模式】(本地内存沙盒演练)"
      : "已切换为【LIVE 生产后端模式】(直连 FastAPI :8000 与真实数据库)";
    if (modeToastTimer) clearTimeout(modeToastTimer);
    modeToastTimer = window.setTimeout(() => {
      modeToastMsg.value = "";
    }, 3000);
  }
);

function navigateToView(viewName: string) {
  currentView.value = viewName;
}
provide("navigateToView", navigateToView);

const activeComponent = computed(() => {
  switch (currentView.value) {
    case "view-dashboard":
      return DashboardView;
    case "view-chat":
      return AgentCockpitView;
    case "view-monitor":
      return AgentMonitorView;
    case "view-connections":
      return ConnectionConfigView;
    case "view-terminal":
      return WebPtyTerminalView;
    case "view-permissions":
      return AgentPermissionsView;
    case "view-logs-reports":
      return LogsReportsView;
    case "view-settings":
      return SettingsView;
    default:
      return AgentCockpitView;
  }
});
</script>
