<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览与控制栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">手动交互终端 (Web-PTY)</h1>
      </div>

      <!-- 设备选择与会话控制 -->
      <div class="flex items-center gap-2.5">
        <!-- 录像状态徽标 -->
        <div class="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] text-[11px] font-mono border border-[var(--theme-danger-border)]">
          <span class="w-2 h-2 rounded-full bg-[var(--theme-danger)] animate-ping"></span>
          <span>REC: .cast SHA-256</span>
        </div>

        <!-- 目标设备下拉切换 -->
        <select
          v-model="selectedDeviceId"
          @change="reconnectTerminal"
          class="px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] font-mono shadow-sm focus:outline-none focus:border-[var(--theme-primary)]"
        >
          <option v-for="d in deviceStore.devices" :key="d.id" :value="d.id">
            {{ d.name }} ({{ d.device_type }})
          </option>
        </select>

        <!-- 清屏按钮 -->
        <button
          @click="clearTerminal"
          class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-body)] hover:text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] transition-all shadow-sm"
          title="清理终端屏幕"
        >
          清屏
        </button>

        <!-- 重连按钮 -->
        <button
          @click="reconnectTerminal"
          class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary)] hover:text-white border border-[var(--theme-primary-border)] transition-all flex items-center gap-1 shadow-sm"
        >
          <span>重连</span>
        </button>
      </div>
    </div>

    <!-- 终端主视窗容器 -->
    <div class="flex-1 min-h-0 pt-4 flex flex-col">
      <div
        class="w-full h-full rounded-2xl overflow-hidden border border-[var(--theme-border-terminal)] shadow-xl flex flex-col bg-[var(--theme-bg-terminal)]"
      >
        <!-- 终端顶栏装饰条 (macOS 风格深色视窗顶栏) -->
        <div class="flex items-center justify-between px-4 py-2.5 bg-[var(--theme-bg-terminal-header)] border-b border-[var(--theme-border-terminal)] select-none flex-shrink-0">
          <div class="flex items-center gap-2">
            <span class="w-3 h-3 rounded-full bg-[#ff5f56] inline-block"></span>
            <span class="w-3 h-3 rounded-full bg-[#ffbd2e] inline-block"></span>
            <span class="w-3 h-3 rounded-full bg-[#27c93f] inline-block"></span>
            <span class="text-xs font-mono text-neutral-300 ml-2 font-medium">
              ssh://admin@{{ currentDeviceName }} (PTY: xterm-256color)
            </span>
          </div>

          <div class="flex items-center gap-3 text-[11px] font-mono text-neutral-400">
            <span class="text-[var(--theme-accent)]">
              [LineBuffer: ACTIVE]
            </span>
            <span class="flex items-center gap-1 text-[var(--theme-primary)] font-semibold">
              <span class="w-1.5 h-1.5 rounded-full bg-[var(--theme-primary)] animate-pulse"></span>
              {{ terminalClientStatus }}
            </span>
            <span>UTF-8</span>
          </div>
        </div>

        <!-- xterm DOM 挂载节点 -->
        <div ref="terminalContainerRef" class="flex-1 w-full h-full p-2.5 overflow-hidden bg-[var(--theme-bg-terminal)]"></div>

        <!-- 终端底栏状态信息 -->
        <div class="px-4 py-1.5 bg-[var(--theme-bg-terminal-header)] border-t border-[var(--theme-border-terminal)] flex items-center justify-between text-[11px] font-mono text-neutral-400 select-none flex-shrink-0">
          <div class="flex items-center gap-3">
            <span>规则防御: <strong class="text-[var(--theme-primary)]">P0_CRITICAL (BLOCK & SIGINT)</strong></span>
            <span>•</span>
            <span>传输模式: <strong :class="modeStore.isMockMode ? 'text-[var(--theme-accent)]' : 'text-[var(--theme-primary)]'">{{ modeStore.isMockMode ? 'MOCK 本地虚拟环回' : 'LIVE 网关直连' }}</strong></span>
          </div>
          <div class="flex items-center gap-2">
            <span>视口: {{ terminalCols }}x{{ terminalRows }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, computed, watch } from "vue";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import "@xterm/xterm/css/xterm.css";
import { useDeviceStore } from "../stores/deviceStore";
import { useTerminalStore } from "../stores/terminalStore";
import { useThemeStore } from "../stores/themeStore";
import { useModeStore } from "../stores/modeStore";
import { TerminalWsClient } from "../api/terminal-ws";
import type { DeviceItem } from "../services/mockData";

const deviceStore = useDeviceStore();
const terminalStore = useTerminalStore();
const themeStore = useThemeStore();
const modeStore = useModeStore();

const selectedDeviceId = ref<string>(
  (terminalStore.currentDeviceId && terminalStore.currentDeviceId !== "dev-sw-core-01") ? terminalStore.currentDeviceId :
  (deviceStore.selectedDeviceId && deviceStore.selectedDeviceId !== "dev-sw-core-01") ? deviceStore.selectedDeviceId :
  (deviceStore.devices[0]?.id || (modeStore.isMockMode ? "dev-sw-core-01" : "2"))
);
const terminalContainerRef = ref<HTMLElement | null>(null);
const terminalClientStatus = ref("CONNECTED");
const terminalCols = ref(80);
const terminalRows = ref(24);

let term: Terminal | null = null;
let fitAddon: FitAddon | null = null;
let wsClient: TerminalWsClient | null = null;

const currentDeviceName = computed(() => {
  const d = deviceStore.devices.find((item: DeviceItem) => String(item.id) === String(selectedDeviceId.value));
  return d ? d.name : (selectedDeviceId.value || "terminal");
});

// 计算与当前主题契合的 xterm 调色字典
function getXtermTheme(theme: string) {
  if (theme === "warm") {
    return {
      background: "#1c1917", // warm charcoal
      foreground: "#f5f5f4",
      cursor: "#4a9d9a",     // warm primary teal
      cursorAccent: "#1c1917",
      selectionBackground: "rgba(74, 157, 154, 0.35)",
      selectionForeground: "#ffffff",
      black: "#292524",
      red: "#c17767",        // warm coral danger
      green: "#4a9d9a",      // warm primary teal
      yellow: "#e8b86d",     // warm golden accent
      blue: "#60a5fa",
      magenta: "#c084fc",
      cyan: "#5eead4",
      white: "#fafaf9",
      brightBlack: "#57534e",
      brightRed: "#e07a67",
      brightGreen: "#5bbcb9",
      brightYellow: "#f5c77e",
      brightBlue: "#93c5fd",
      brightMagenta: "#d8b4fe",
      brightCyan: "#99f6e4",
      brightWhite: "#ffffff",
    };
  } else if (theme === "warm-dark") {
    return {
      background: "#141110", // deep espresso black
      foreground: "#f5eee9",
      cursor: "#56aba8",     // warm-dark bright teal
      cursorAccent: "#141110",
      selectionBackground: "rgba(86, 171, 168, 0.4)",
      selectionForeground: "#ffffff",
      black: "#1c1816",
      red: "#d98573",        // warm-dark coral
      green: "#56aba8",      // warm-dark teal
      yellow: "#f2c57c",     // warm-dark golden
      blue: "#60a5fa",
      magenta: "#c084fc",
      cyan: "#5eead4",
      white: "#f5eee9",
      brightBlack: "#4f443e",
      brightRed: "#e89987",
      brightGreen: "#6ec2bf",
      brightYellow: "#ffd699",
      brightBlue: "#93c5fd",
      brightMagenta: "#d8b4fe",
      brightCyan: "#99f6e4",
      brightWhite: "#ffffff",
    };
  } else if (theme === "notion-dark") {
    return {
      background: "#121212", // pitch dark notion canvas
      foreground: "#ececec",
      cursor: "#eb5757",     // notion red
      cursorAccent: "#121212",
      selectionBackground: "rgba(235, 87, 87, 0.35)",
      selectionForeground: "#ffffff",
      black: "#1a1a1a",
      red: "#eb5757",
      green: "#10b981",
      yellow: "#eab308",
      blue: "#3b82f6",
      magenta: "#ec4899",
      cyan: "#06b6d4",
      white: "#ececec",
      brightBlack: "#404040",
      brightRed: "#f87171",
      brightGreen: "#34d399",
      brightYellow: "#fde047",
      brightBlue: "#60a5fa",
      brightMagenta: "#f472b6",
      brightCyan: "#22d3ee",
      brightWhite: "#ffffff",
    };
  } else {
    // Notion Minimalist
    return {
      background: "#18181b", // deep zinc / obsidian
      foreground: "#f4f4f5",
      cursor: "#eb5757",     // notion signature red
      cursorAccent: "#18181b",
      selectionBackground: "rgba(235, 87, 87, 0.3)",
      selectionForeground: "#ffffff",
      black: "#27272a",
      red: "#eb5757",        // notion red
      green: "#10b981",      // emerald
      yellow: "#dfab01",     // amber
      blue: "#3b82f6",
      magenta: "#ec4899",
      cyan: "#06b6d4",
      white: "#f4f4f5",
      brightBlack: "#52525b",
      brightRed: "#f87171",
      brightGreen: "#34d399",
      brightYellow: "#fbbf24",
      brightBlue: "#60a5fa",
      brightMagenta: "#f472b6",
      brightCyan: "#22d3ee",
      brightWhite: "#ffffff",
    };
  }
}

function initXterm() {
  if (!terminalContainerRef.value) return;

  term = new Terminal({
    cursorBlink: true,
    fontFamily: 'Menlo, Monaco, "Courier New", Consolas, monospace',
    fontSize: 13,
    lineHeight: 1.25,
    theme: getXtermTheme(themeStore.currentTheme),
  });

  fitAddon = new FitAddon();
  term.loadAddon(fitAddon);
  term.open(terminalContainerRef.value);
  fitAddon.fit();

  terminalCols.value = term.cols;
  terminalRows.value = term.rows;

  // 挂载通信客户端
  wsClient = new TerminalWsClient(
    selectedDeviceId.value,
    (data: string) => {
      term?.write(data);
    },
    (status: string) => {
      terminalClientStatus.value = status.toUpperCase();
      terminalStore.setStatus(status as any);
    }
  );

  wsClient.connect(term.cols, term.rows);

  // 用户击键直传
  term.onData((data: string) => {
    wsClient?.send(data);
  });

  // 窗口 Resize 监听
  window.addEventListener("resize", handleResize);
}

function handleResize() {
  if (fitAddon && term && wsClient) {
    fitAddon.fit();
    terminalCols.value = term.cols;
    terminalRows.value = term.rows;
    wsClient.sendResize(term.cols, term.rows);
  }
}

function clearTerminal() {
  term?.clear();
}

function reconnectTerminal() {
  terminalStore.setDevice(selectedDeviceId.value);
  if (wsClient) {
    wsClient.disconnect();
  }
  if (term) {
    term.reset();
  }
  wsClient = new TerminalWsClient(
    selectedDeviceId.value,
    (data: string) => {
      term?.write(data);
    },
    (status: string) => {
      terminalClientStatus.value = status.toUpperCase();
      terminalStore.setStatus(status as any);
    }
  );
  if (term) {
    wsClient.connect(term.cols, term.rows);
  }
}

// 动态响应主题切换
watch(
  () => themeStore.currentTheme,
  (newTheme) => {
    if (term) {
      term.options.theme = getXtermTheme(newTheme);
    }
  }
);

// 动态响应外部选定设备变化
watch(
  () => terminalStore.currentDeviceId,
  (newId) => {
    if (newId && newId !== selectedDeviceId.value) {
      selectedDeviceId.value = newId;
      reconnectTerminal();
    }
  }
);

// 动态响应工作模式切换 (Mock <-> Live)
watch(
  () => modeStore.isMockMode,
  () => {
    if (modeStore.isMockMode) {
      selectedDeviceId.value = "dev-sw-core-01";
    } else if (deviceStore.devices.length > 0) {
      selectedDeviceId.value = String(deviceStore.devices[0].id);
    } else {
      selectedDeviceId.value = "2";
    }
    terminalStore.setDevice(selectedDeviceId.value);
    reconnectTerminal();
  }
);

// 动态响应设备列表变更
watch(
  () => deviceStore.devices,
  (newDevices) => {
    if (newDevices.length > 0 && !newDevices.some((d: DeviceItem) => String(d.id) === String(selectedDeviceId.value))) {
      selectedDeviceId.value = String(newDevices[0].id);
      reconnectTerminal();
    }
  },
  { deep: true }
);

onMounted(async () => {
  if (deviceStore.devices.length === 0) {
    await deviceStore.fetchDevices();
  }
  if (!modeStore.isMockMode && deviceStore.devices.length > 0) {
    if (!deviceStore.devices.some((d: DeviceItem) => String(d.id) === String(selectedDeviceId.value))) {
      selectedDeviceId.value = String(deviceStore.devices[0].id);
      terminalStore.setDevice(selectedDeviceId.value);
    }
  }
  initXterm();
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", handleResize);
  wsClient?.disconnect();
  term?.dispose();
});
</script>
