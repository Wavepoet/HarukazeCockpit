<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">设备与资产拓扑</h1>
        <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
          Agentless 零侵入免客户端纳管（Linux 原生管道 / 网络设备 SSH AAA 状态机），支持声明式巡检命令集与 SHA-256 快照存证
        </p>
      </div>

      <div class="flex items-center gap-2">
        <button
          @click="deviceStore.fetchDevices"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="23 4 23 10 17 10"></polyline>
            <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>
          </svg>
          <span>刷新资产清单</span>
        </button>
      </div>
    </div>

    <!-- 资产网格卡片列表 -->
    <div class="flex-1 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 xl:grid-cols-4 gap-5 pt-5 overflow-y-auto pr-1">
      <div
        v-for="dev in deviceStore.devices"
        :key="dev.id"
        class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)] hover:shadow-[var(--theme-shadow)] transition-all flex flex-col justify-between"
      >
        <!-- 卡片头部 -->
        <div class="flex flex-col gap-3">
          <div class="flex items-start justify-between">
            <div class="flex items-center gap-2.5">
              <div
                class="w-10 h-10 rounded-xl flex items-center justify-center font-bold text-xs"
                :class="getVendorBadgeClass(dev.device_type)"
              >
                {{ getVendorShort(dev.device_type) }}
              </div>
              <div class="flex flex-col">
                <span class="font-bold text-sm text-[var(--theme-text-title)]">{{ dev.name }}</span>
                <span class="font-mono text-[11px] text-[var(--theme-text-muted)]">{{ dev.host }}:{{ dev.port }}</span>
              </div>
            </div>

            <!-- 在线状态点 -->
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold border"
              :class="dev.status === 'online' ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30' : dev.status === 'warning' ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30' : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30'"
            >
              {{ dev.status.toUpperCase() }}
            </span>
          </div>

          <p class="text-xs text-[var(--theme-text-muted)] line-clamp-2 leading-relaxed">
            {{ dev.description }}
          </p>

          <!-- 性能指标 (CPU / MEM / BGP) -->
          <div class="grid grid-cols-2 gap-2 p-2.5 rounded-xl bg-[var(--theme-border-subtle)] text-xs">
            <div class="flex flex-col">
              <span class="text-[10px] text-[var(--theme-text-muted)]">CPU 负载</span>
              <span class="font-bold font-mono text-[var(--theme-text-title)]">{{ dev.cpu_percent }}%</span>
            </div>
            <div class="flex flex-col">
              <span class="text-[10px] text-[var(--theme-text-muted)]">内存占用</span>
              <span class="font-bold font-mono text-[var(--theme-text-title)]">{{ dev.memory_percent }}%</span>
            </div>
            <div class="col-span-2 flex flex-col pt-1 border-t border-[var(--theme-border)]">
              <span class="text-[10px] text-[var(--theme-text-muted)]">BGP / 路由状态</span>
              <span
                class="font-mono text-[11px] font-bold truncate"
                :class="dev.bgp_state?.toLowerCase().includes('established') ? 'text-emerald-500' : (dev.bgp_state?.toLowerCase().includes('idle') || dev.bgp_state?.toLowerCase().includes('down')) ? 'text-rose-500' : 'text-amber-500'"
              >
                {{ dev.bgp_state }}
              </span>
            </div>
          </div>

          <!-- 最近快照元数据 -->
          <div class="flex flex-col gap-1 text-[11px]">
            <span class="text-[var(--theme-text-muted)] text-[10px]">最近快照指纹 (SHA-256):</span>
            <code class="px-2 py-1 rounded bg-[var(--theme-border-subtle)] text-[10px] font-mono text-[var(--theme-text-title)] truncate">
              {{ dev.snapshot_hash }}
            </code>
          </div>
        </div>

        <!-- 底部快捷动作 -->
        <div class="flex items-center gap-2 pt-4 mt-2 border-t border-[var(--theme-border)]">
          <button
            @click="testProbe(dev.id)"
            class="flex-1 py-1.5 px-2 rounded-lg text-xs font-semibold bg-[var(--theme-border-subtle)] hover:bg-[var(--theme-border)] text-[var(--theme-text-title)] transition-colors text-center"
          >
            连通性探测
          </button>
          <button
            @click="takeSnapshot(dev.id)"
            class="flex-1 py-1.5 px-2 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] hover:bg-[var(--theme-primary-hover)] text-[var(--theme-primary)] hover:text-white border border-[var(--theme-primary-border)] transition-colors text-center"
          >
            采集巡检快照
          </button>
        </div>
      </div>
    </div>

    <!-- 弹窗 Toast 提示 -->
    <div
      v-if="toastMsg"
      class="fixed bottom-6 right-6 z-50 px-4 py-2.5 rounded-xl bg-[var(--theme-text-title)] text-white text-xs font-medium shadow-2xl animate-decision-pop"
    >
      {{ toastMsg }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useDeviceStore } from "../stores/deviceStore";

const deviceStore = useDeviceStore();
const toastMsg = ref("");

function showToast(msg: string) {
  toastMsg.value = msg;
  setTimeout(() => {
    toastMsg.value = "";
  }, 2500);
}

function getVendorShort(type: string) {
  if (type === "cisco_ios") return "CSCO";
  if (type === "huawei_vrp") return "HW";
  if (type === "arista_eos") return "ARST";
  return "LNX";
}

function getVendorBadgeClass(type: string) {
  if (type === "cisco_ios") return "bg-blue-100 text-blue-700 border border-blue-200";
  if (type === "huawei_vrp") return "bg-red-100 text-red-700 border border-red-200";
  if (type === "arista_eos") return "bg-emerald-100 text-emerald-700 border border-emerald-200";
  return "bg-amber-100 text-amber-800 border border-amber-200";
}

async function testProbe(id: string) {
  const res = await deviceStore.testConnection(id);
  showToast(`[${id}] 探测成功: ${res.latency_ms}ms, ${res.message}`);
}

async function takeSnapshot(id: string) {
  const res = await deviceStore.triggerSnapshot(id);
  showToast(`[${id}] 快照采集成功: ${res.hash}`);
}
</script>
