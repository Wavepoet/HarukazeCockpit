<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览与控制栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('terminal.title') }}</h1>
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
          :title="t('terminal.clearTooltip')"
        >
          {{ t('terminal.clear') }}
        </button>

        <!-- 重连按钮 -->
        <button
          @click="reconnectTerminal"
          class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary)] hover:text-white border border-[var(--theme-primary-border)] transition-all flex items-center gap-1 shadow-sm"
        >
          <span>{{ t('terminal.reconnect') }}</span>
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
            <span class="flex items-center gap-1 font-semibold" :class="statusTextClass">
              <span class="w-1.5 h-1.5 rounded-full" :class="statusDotClass"></span>
              {{ terminalClientStatus }}
            </span>
            <span>UTF-8</span>
          </div>
        </div>

        <!-- 断连警告横幅 -->
        <div
          v-if="terminalClientStatus === 'DISCONNECTED'"
          class="px-4 py-2 bg-[var(--theme-danger-bg)] border-b border-[var(--theme-danger-border)] flex items-center justify-between text-xs text-[var(--theme-danger)] flex-shrink-0"
        >
          <div class="flex items-center gap-2">
            <span class="font-bold">⚠️ 会话已断开 (Session Disconnected)</span>
            <span class="text-[11px] opacity-80">远程连接或 WebSocket 已关闭，击键将无法传输。</span>
          </div>
          <button
            @click="reconnectTerminal"
            class="px-2.5 py-0.5 rounded text-[11px] font-bold bg-[var(--theme-danger)] text-white hover:opacity-90 transition-opacity cursor-pointer"
          >
            {{ t('terminal.reconnect') }}
          </button>
        </div>

        <!-- xterm DOM 挂载节点 -->
        <div ref="terminalContainerRef" class="flex-1 w-full h-full p-2.5 overflow-hidden bg-[var(--theme-bg-terminal)]"></div>

        <!-- 终端底栏状态信息 -->
        <div class="px-4 py-1.5 bg-[var(--theme-bg-terminal-header)] border-t border-[var(--theme-border-terminal)] flex items-center justify-between text-[11px] font-mono text-neutral-400 select-none flex-shrink-0">
          <div class="flex items-center gap-3">
            <span>{{ t('terminal.defense') }} <strong class="text-[var(--theme-primary)]">P0_CRITICAL (BLOCK & SIGINT)</strong></span>
            <span>•</span>
            <span>{{ t('terminal.mode') }}</span>
          </div>
          <div class="flex items-center gap-2">
            <span>{{ t('terminal.viewport') }} {{ terminalCols }}x{{ terminalRows }}</span>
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
import { useI18n } from "../i18n";
import { TerminalWsClient } from "../api/terminal-ws";
import type { DeviceItem } from "../types/models";

const deviceStore = useDeviceStore();
const terminalStore = useTerminalStore();
const themeStore = useThemeStore();
const { t } = useI18n();

const selectedDeviceId = ref<string>(
  terminalStore.currentDeviceId ||
  deviceStore.selectedDeviceId ||
  (deviceStore.devices[0]?.id ? String(deviceStore.devices[0].id) : "")
);
const terminalContainerRef = ref<HTMLElement | null>(null);
const terminalClientStatus = ref("CONNECTING");
const terminalCols = ref(80);
const terminalRows = ref(24);

const statusTextClass = computed(() => {
  if (terminalClientStatus.value === "CONNECTED") return "text-emerald-500 font-bold";
  if (terminalClientStatus.value === "CONNECTING") return "text-amber-500 font-bold";
  return "text-rose-500 font-bold";
});

const statusDotClass = computed(() => {
  if (terminalClientStatus.value === "CONNECTED") return "bg-emerald-500 animate-pulse";
  if (terminalClientStatus.value === "CONNECTING") return "bg-amber-500 animate-ping";
  return "bg-rose-500";
});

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
  } else if (theme === "hzrukaze-dark" || theme === "notion-dark") {
    return {
      background: "#121212", // pitch dark canvas
      foreground: "#ececec",
      cursor: "#eb5757",     // hzrukaze red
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
  } else if (theme === "pure-light") {
    return {
      background: "#f8fafc", // ultra light canvas
      foreground: "#0f172a",
      cursor: "#0f172a",
      cursorAccent: "#f8fafc",
      selectionBackground: "rgba(15, 23, 42, 0.2)",
      selectionForeground: "#000000",
      black: "#1e293b",
      red: "#ef4444",
      green: "#10b981",
      yellow: "#f59e0b",
      blue: "#2563eb",
      magenta: "#9333ea",
      cyan: "#0891b2",
      white: "#f8fafc",
      brightBlack: "#64748b",
      brightRed: "#dc2626",
      brightGreen: "#059669",
      brightYellow: "#d97706",
      brightBlue: "#1d4ed8",
      brightMagenta: "#7e22ce",
      brightCyan: "#0e7490",
      brightWhite: "#0f172a",
    };
  } else if (theme === "pure-dark") {
    return {
      background: "#000000", // true black
      foreground: "#f8fafc",
      cursor: "#ffffff",
      cursorAccent: "#000000",
      selectionBackground: "rgba(255, 255, 255, 0.3)",
      selectionForeground: "#ffffff",
      black: "#18181b",
      red: "#ef4444",
      green: "#10b981",
      yellow: "#f59e0b",
      blue: "#3b82f6",
      magenta: "#c084fc",
      cyan: "#06b6d4",
      white: "#f8fafc",
      brightBlack: "#52525b",
      brightRed: "#f87171",
      brightGreen: "#34d399",
      brightYellow: "#fde047",
      brightBlue: "#60a5fa",
      brightMagenta: "#d8b4fe",
      brightCyan: "#22d3ee",
      brightWhite: "#ffffff",
    };
  } else if (theme === "blue-pink") {
    return {
      background: "#0f172a", // deep midnight slate
      foreground: "#e2e8f0",
      cursor: "#f5a9b8",     // MTF soft pink cursor
      cursorAccent: "#0f172a",
      selectionBackground: "rgba(91, 206, 250, 0.35)",
      selectionForeground: "#ffffff",
      black: "#1e293b",
      red: "#f43f5e",
      green: "#10b981",
      yellow: "#fbbf24",
      blue: "#5bcefa",       // MTF sky blue
      magenta: "#f5a9b8",    // MTF soft pink
      cyan: "#5bcefa",
      white: "#f8fafc",
      brightBlack: "#475569",
      brightRed: "#fb7185",
      brightGreen: "#34d399",
      brightYellow: "#fde047",
      brightBlue: "#7cd7fb",
      brightMagenta: "#f8bec9",
      brightCyan: "#7cd7fb",
      brightWhite: "#ffffff",
    };
  } else {
    // hzrukaze Minimalist (notion)
    return {
      background: "#18181b", // deep zinc / obsidian
      foreground: "#f4f4f5",
      cursor: "#eb5757",     // hzrukaze signature red
      cursorAccent: "#18181b",
      selectionBackground: "rgba(235, 87, 87, 0.3)",
      selectionForeground: "#ffffff",
      black: "#27272a",
      red: "#eb5757",        // red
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
  terminalClientStatus.value = "CONNECTING";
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
  if (deviceStore.devices.length > 0) {
    if (!selectedDeviceId.value || !deviceStore.devices.some((d: DeviceItem) => String(d.id) === String(selectedDeviceId.value))) {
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
