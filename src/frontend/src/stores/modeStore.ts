import { defineStore } from "pinia";
import { ref } from "vue";

export const useModeStore = defineStore("mode", () => {
  const backendOnline = ref<boolean>(false);
  const isProbing = ref<boolean>(false);
  const isRehydrating = ref<boolean>(false);

  // 彻底清除所有历史遗留的旧版本 localStorage / sessionStorage 污染
  try {
    localStorage.removeItem("hzrukaze_mock_mode");
    localStorage.removeItem("hzrukaze_user_explicit_mock");
    sessionStorage.removeItem("hzrukaze_session_explicit_mock");
  } catch {
    // ignore
  }

  async function refreshAllStores() {
    isRehydrating.value = true;
    try {
      const { useDeviceStore } = await import("./deviceStore");
      const { useWorkflowStore } = await import("./workflowStore");
      const { useRuleStore } = await import("./ruleStore");
      const { useAuditStore } = await import("./auditStore");

      const deviceStore = useDeviceStore();
      const workflowStore = useWorkflowStore();
      const ruleStore = useRuleStore();
      const auditStore = useAuditStore();

      await Promise.allSettled([
        deviceStore.fetchDevices(),
        workflowStore.fetchRuns(),
        ruleStore.fetchRules(),
        auditStore.fetchLogs(),
      ]);
    } catch (err) {
      console.warn("Failed to rehydrate stores:", err);
    } finally {
      isRehydrating.value = false;
    }
  }

  async function probeBackend() {
    isProbing.value = true;
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 2000);
      const res = await fetch("/api/v1/health", { signal: controller.signal });
      clearTimeout(timer);
      backendOnline.value = res.ok;
    } catch {
      backendOnline.value = false;
    } finally {
      isProbing.value = false;
    }
  }

  async function initMode() {
    probeBackend();
    await refreshAllStores();
  }

  return {
    backendOnline,
    isProbing,
    isRehydrating,
    probeBackend,
    refreshAllStores,
    initMode,
  };
});
