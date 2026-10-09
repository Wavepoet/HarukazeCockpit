import { defineStore } from "pinia";
import { ref } from "vue";

export const useTerminalStore = defineStore("terminal", () => {
  const currentDeviceId = ref<string>("");
  const connectionStatus = ref<"connected" | "disconnected" | "connecting">("connected");
  const isRecording = ref<boolean>(true);
  const recordingFilename = ref<string>("live-terminal-audit.cast");

  function setDevice(id: string) {
    currentDeviceId.value = id;
  }

  function setStatus(status: "connected" | "disconnected" | "connecting") {
    connectionStatus.value = status;
  }

  return {
    currentDeviceId,
    connectionStatus,
    isRecording,
    recordingFilename,
    setDevice,
    setStatus,
  };
});
