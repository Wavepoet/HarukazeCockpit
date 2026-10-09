import { defineStore } from "pinia";
import { ref } from "vue";
import { api, type DryRunResponse } from "../api/client";
import type { SecurityRuleItem } from "../services/mockData";

export const useRuleStore = defineStore("rule", () => {
  const rules = ref<SecurityRuleItem[]>([]);
  const loading = ref(false);
  const dryRunResult = ref<DryRunResponse | null>(null);

  async function fetchRules() {
    loading.value = true;
    try {
      rules.value = await api.getRules();
    } finally {
      loading.value = false;
    }
  }

  async function syncRules(direction: "db_to_yaml" | "yaml_to_db") {
    const res = await api.syncRules(direction);
    await fetchRules();
    return res;
  }

  async function runDryRun(commands: string[]) {
    loading.value = true;
    try {
      const res = await api.dryRun(commands);
      dryRunResult.value = res;
      return res;
    } finally {
      loading.value = false;
    }
  }

  return {
    rules,
    loading,
    dryRunResult,
    fetchRules,
    syncRules,
    runDryRun,
  };
});
