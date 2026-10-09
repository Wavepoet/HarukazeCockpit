import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { api } from "../api/client";
import type { AuditRecordItem } from "../services/mockData";

export const useAuditStore = defineStore("audit", () => {
  const logs = ref<AuditRecordItem[]>([]);
  const loading = ref(false);
  const onlyBlocked = ref(false);

  const filteredLogs = computed(() => {
    if (!onlyBlocked.value) return logs.value;
    return logs.value.filter((l) => l.verdict === "BLOCK");
  });

  async function fetchLogs() {
    loading.value = true;
    try {
      logs.value = await api.getAuditLogs();
    } finally {
      loading.value = false;
    }
  }

  function toggleBlockedFilter() {
    onlyBlocked.value = !onlyBlocked.value;
  }

  return {
    logs,
    loading,
    onlyBlocked,
    filteredLogs,
    fetchLogs,
    toggleBlockedFilter,
  };
});
