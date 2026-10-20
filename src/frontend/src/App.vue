<template>
  <!-- 未登录状态强制展示纯红独立科技工业风登录页面 (不随系统主题变动，杜绝信息泄露) -->
  <LoginView v-if="!authStore.isAuthenticated" @login-success="handleLoginSuccess" />

  <!-- 已登录状态展示完整智能运维驾驶舱 -->
  <div v-else class="flex w-screen h-screen overflow-hidden bg-[var(--theme-bg-stage)] text-[var(--theme-text-body)]">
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, provide } from "vue";
import CockpitSidebar from "./components/layout/CockpitSidebar.vue";
import LoginView from "./views/LoginView.vue";
import DashboardView from "./views/DashboardView.vue";
import AgentCockpitView from "./views/AgentCockpitView.vue";
import AgentMonitorView from "./views/AgentMonitorView.vue";
import ConnectionConfigView from "./views/ConnectionConfigView.vue";
import AgentPermissionsView from "./views/AgentPermissionsView.vue";
import LogsReportsView from "./views/LogsReportsView.vue";
import SettingsView from "./views/SettingsView.vue";
import WebPtyTerminalView from "./views/WebPtyTerminalView.vue";
import { useAuthStore } from "./stores/authStore";

const authStore = useAuthStore();
const currentView = ref("view-chat");

function navigateToView(viewName: string) {
  currentView.value = viewName;
}
provide("navigateToView", navigateToView);

function handleLoginSuccess() {
  currentView.value = "view-chat";
}

function handleUnauthorizedEvent() {
  authStore.clearAuth();
}

onMounted(() => {
  window.addEventListener("hz:unauthorized", handleUnauthorizedEvent);
});

onUnmounted(() => {
  window.removeEventListener("hz:unauthorized", handleUnauthorizedEvent);
});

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
