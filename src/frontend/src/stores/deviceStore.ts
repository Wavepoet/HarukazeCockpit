import { defineStore } from "pinia";
import { ref } from "vue";
import { api } from "../api/client";
import type { DeviceItem } from "../types/models";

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
    deleteDevice,
  };
});
