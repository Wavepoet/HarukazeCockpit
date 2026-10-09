import { defineStore } from "pinia";
import { ref } from "vue";
import { api } from "../api/client";
import type { DeviceItem } from "../services/mockData";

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

  return {
    devices,
    loading,
    selectedDeviceId,
    fetchDevices,
    testConnection,
    triggerSnapshot,
  };
});
