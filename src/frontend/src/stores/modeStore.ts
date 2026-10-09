import { defineStore } from "pinia";
import { ref } from "vue";

function getInitialMockMode(): boolean {
  try {
    // 彻底清除所有历史遗留的旧版本 localStorage 污染，防止任何旧缓存强行锁定 Mock
    localStorage.removeItem("hzrukaze_mock_mode");
    localStorage.removeItem("hzrukaze_user_explicit_mock");

    // 严禁默认使用 Mock 模式！系统启动及页面加载时默认 100% 必须直连 Live 生产环境 (false)
    // 只有当用户在当前会话 (sessionStorage) 中明确手动切换到 Mock 时才临时启用
    const sessionMock = sessionStorage.getItem("hzrukaze_session_explicit_mock");
    return sessionMock === "1";
  } catch {
    return false;
  }
}

export const useModeStore = defineStore("mode", () => {
  // 默认启动时强制 Live 生产直连模式（isMockMode 为 false）
  const isMockMode = ref<boolean>(getInitialMockMode());
  const backendOnline = ref<boolean>(false);
  const isProbing = ref<boolean>(false);
  const isRehydrating = ref<boolean>(false);

  async function refreshAllStores() {
    isRehydrating.value = true;
    try {
      const { useDeviceStore } = await import("./deviceStore");
      const { useWorkflowStore } = await import("./workflowStore");
      const { useRuleStore } = await import("./ruleStore");
      const { useAuditStore } = await import("./auditStore");
      const { useChatStore } = await import("./chatStore");

      const deviceStore = useDeviceStore();
      const workflowStore = useWorkflowStore();
      const ruleStore = useRuleStore();
      const auditStore = useAuditStore();
      const chatStore = useChatStore();

      await Promise.allSettled([
        deviceStore.fetchDevices(),
        workflowStore.fetchRuns(),
        ruleStore.fetchRules(),
        auditStore.fetchLogs(),
      ]);

      // 会话流根据最新工作模式与真实工作流进行重水合
      chatStore.syncWithMode();
    } catch (err) {
      console.warn("Failed to rehydrate stores on mode change:", err);
    } finally {
      isRehydrating.value = false;
    }
  }

  async function setMockMode(val: boolean) {
    isMockMode.value = val;
    try {
      if (val) {
        sessionStorage.setItem("hzrukaze_session_explicit_mock", "1");
      } else {
        sessionStorage.removeItem("hzrukaze_session_explicit_mock");
      }
      localStorage.removeItem("hzrukaze_mock_mode");
      localStorage.removeItem("hzrukaze_user_explicit_mock");
    } catch {
      // ignore
    }
    if (!val) {
      probeBackend();
    }
    await refreshAllStores();
  }

  function toggleMode() {
    setMockMode(!isMockMode.value);
  }

  async function probeBackend() {
    isProbing.value = true;
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 2000);
      const res = await fetch("/api/v1/health", { signal: controller.signal });
      clearTimeout(timer);
      if (res.ok) {
        backendOnline.value = true;
      } else {
        backendOnline.value = false;
      }
    } catch {
      backendOnline.value = false;
    } finally {
      isProbing.value = false;
    }
  }

  async function initMode() {
    try {
      localStorage.removeItem("hzrukaze_mock_mode");
      localStorage.removeItem("hzrukaze_user_explicit_mock");
      const sessionMock = sessionStorage.getItem("hzrukaze_session_explicit_mock");
      isMockMode.value = sessionMock === "1";
    } catch {
      isMockMode.value = false;
    }
    // 并行探测后端健康状态并加载全部真实数据
    probeBackend();
    await refreshAllStores();
  }

  return {
    isMockMode,
    backendOnline,
    isProbing,
    isRehydrating,
    setMockMode,
    toggleMode,
    probeBackend,
    refreshAllStores,
    initMode,
  };
});
