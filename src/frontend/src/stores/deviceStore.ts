import { defineStore } from "pinia";
import { ref } from "vue";
import { api } from "../api/client";
import type { DeviceExtraRuleItem, DeviceItem } from "../types/models";

export const useDeviceStore = defineStore("device", () => {
  const devices = ref<DeviceItem[]>([]);
  const loading = ref(false);
  const selectedDeviceId = ref<string>("");

  async function fetchDevices() {
    loading.value = true;
    try {
      devices.value = await api.getDevices();
      if (!selectedDeviceId.value && devices.value.length > 0) {
        selectedDeviceId.value = devices.value[0].id;
      }
    } finally {
      loading.value = false;
    }
  }

  async function testConnection(id: string) {
    const res = await api.testConnection(id);
    const target = devices.value.find((d) => d.id === id);
    if (target) {
      target.status = (res.success || res.is_alive) ? "online" : "offline";
    }
    return res;
  }

  async function triggerSnapshot(id: string) {
    const res = await api.triggerSnapshot(id);
    const target = devices.value.find((d) => d.id === id);
    if (target) {
      target.last_snapshot_at = res.timestamp;
      target.snapshot_hash = res.hash;
    }
    return res;
  }

  async function updateDevice(id: string, payload: any) {
    const updated = await api.updateDevice(id, payload);
    await fetchDevices();
    return updated;
  }

  async function updateDeviceRuleGroups(id: string, ruleGroups: string[]) {
    const target = devices.value.find((d) => d.id === id);
    const existingMeta = target?.extra_metadata || {};
    const updatedMeta = {
      ...existingMeta,
      rule_groups: ruleGroups,
    };
    const updated = await api.updateDevice(id, { extra_metadata: updatedMeta });
    if (target) {
      target.rule_groups = ruleGroups;
      target.extra_metadata = updatedMeta;
    }
    return updated;
  }

  async function updateDeviceExtraRules(id: string, extraRules: DeviceExtraRuleItem[]) {
    const target = devices.value.find((d) => d.id === id);
    const existingMeta = target?.extra_metadata || {};
    const updatedMeta = {
      ...existingMeta,
      extra_rules: extraRules,
    };
    const updated = await api.updateDevice(id, { extra_metadata: updatedMeta });
    if (target) {
      target.extra_rules = extraRules;
      target.extra_metadata = updatedMeta;
    }
    return updated;
  }

  async function deleteDevice(id: string) {
    await api.deleteDevice(id);
    await fetchDevices();
    if (selectedDeviceId.value === id) {
      selectedDeviceId.value = devices.value.length > 0 ? devices.value[0].id : "";
    }
  }

  return {
    devices,
    loading,
    selectedDeviceId,
    fetchDevices,
    testConnection,
    triggerSnapshot,
    updateDevice,
    updateDeviceRuleGroups,
    updateDeviceExtraRules,
    deleteDevice,
  };
});
