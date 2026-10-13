import { defineStore } from "pinia";
import { ref } from "vue";
import { api, type DryRunResponse } from "../api/client";
import type { RuleGroupItem, SecurityRuleItem } from "../types/models";

export const useRuleStore = defineStore("rule", () => {
  const rules = ref<SecurityRuleItem[]>([]);
  const ruleGroups = ref<RuleGroupItem[]>([]);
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

  async function fetchRuleGroups() {
    try {
      ruleGroups.value = await api.getRuleGroups();
    } catch (err) {
      console.error("Failed to fetch rule groups:", err);
    }
  }

  async function createRule(payload: {
    rule_id: string;
    name: string;
    category: "command" | "code";
    platform?: string;
    pattern: string;
    action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
    risk_level?: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
    description?: string;
    enabled?: boolean;
  }) {
    loading.value = true;
    try {
      const created = await api.createRule(payload);
      rules.value.unshift(created);
      return created;
    } finally {
      loading.value = false;
    }
  }

  async function updateRule(
    ruleId: string,
    payload: {
      name?: string;
      category?: "command" | "code";
      platform?: string;
      pattern?: string;
      action?: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
      risk_level?: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
      description?: string;
      enabled?: boolean;
    }
  ) {
    const updated = await api.updateRule(ruleId, payload);
    const idx = rules.value.findIndex((r) => r.rule_id === ruleId || r.id === ruleId);
    if (idx !== -1) {
      rules.value[idx] = updated;
    }
    return updated;
  }

  async function toggleRule(ruleId: string, enabled: boolean) {
    return await updateRule(ruleId, { enabled });
  }

  async function deleteRule(ruleId: string) {
    await api.deleteRule(ruleId);
    rules.value = rules.value.filter((r) => r.rule_id !== ruleId && r.id !== ruleId);
  }

  async function syncRules(direction: "db_to_yaml" | "yaml_to_db") {
    const res = await api.syncRules(direction);
    await fetchRules();
    return res;
  }

  async function runDryRun(
    commands: string[],
    deviceId?: number | string | null,
    ruleGroupsParam?: string[] | null,
    extraRulesParam?: any[] | null
  ) {
    loading.value = true;
    try {
      const res = await api.dryRun(commands, deviceId, ruleGroupsParam, extraRulesParam);
      dryRunResult.value = res;
      return res;
    } finally {
      loading.value = false;
    }
  }

  async function createRuleGroup(payload: {
    id?: string;
    name: string;
    description?: string;
    target_category?: string;
    rule_ids?: string[];
  }) {
    loading.value = true;
    try {
      const created = await api.createRuleGroup(payload);
      ruleGroups.value.push(created);
      return created;
    } finally {
      loading.value = false;
    }
  }

  async function deleteRuleGroup(groupId: string) {
    loading.value = true;
    try {
      await api.deleteRuleGroup(groupId);
      ruleGroups.value = ruleGroups.value.filter((g) => g.id !== groupId);
    } finally {
      loading.value = false;
    }
  }

  return {
    rules,
    ruleGroups,
    loading,
    dryRunResult,
    fetchRules,
    fetchRuleGroups,
    createRule,
    createRuleGroup,
    deleteRuleGroup,
    updateRule,
    toggleRule,
    deleteRule,
    syncRules,
    runDryRun,
  };
});
