<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览栏与筛选控制 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">审计日志与存证中心</h1>
        <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
          全链路命令交互流水存证、高危阻断审计追溯及 Asciinema v2 (.cast) 会话指纹核验
        </p>
      </div>

      <div class="flex items-center gap-3">
        <!-- 仅看高危阻断筛选开关 -->
        <button
          @click="auditStore.toggleBlockedFilter"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 border"
          :class="auditStore.onlyBlocked ? 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border-[var(--theme-danger-border)]' : 'bg-[var(--theme-bg-card)] text-[var(--theme-text-title)] border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)]'"
        >
          <span class="w-2 h-2 rounded-full" :class="auditStore.onlyBlocked ? 'bg-[var(--theme-danger)]' : 'bg-gray-400'"></span>
          <span>仅看阻断事件 (BLOCK)</span>
        </button>

        <button
          @click="auditStore.fetchLogs"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] hover:text-white border border-[var(--theme-primary-border)] transition-all"
        >
          刷新流水
        </button>
      </div>
    </div>

    <!-- 审计流水数据表格 -->
    <div class="flex-1 min-h-0 pt-4 flex flex-col">
      <div class="flex-1 overflow-y-auto rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)]">
        <table class="w-full text-left text-xs border-collapse">
          <thead class="sticky top-0 bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] text-[10px] uppercase font-mono border-b border-[var(--theme-border)]">
            <tr>
              <th class="py-2.5 px-3">时间戳</th>
              <th class="py-2.5 px-3">操作人员</th>
              <th class="py-2.5 px-3">目标资产</th>
              <th class="py-2.5 px-4">执行命令</th>
              <th class="py-2.5 px-3">仲裁裁决</th>
              <th class="py-2.5 px-2">耗时</th>
              <th class="py-2.5 px-3">存证录像 / 哈希</th>
              <th class="py-2.5 px-3 text-right">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[var(--theme-border)] font-mono text-[11px]">
            <tr
              v-for="log in auditStore.filteredLogs"
              :key="log.id"
              class="hover:bg-[var(--theme-border-subtle)] transition-colors"
            >
              <td class="py-2.5 px-3 text-[var(--theme-text-muted)]">
                {{ log.timestamp }}
              </td>
              <td class="py-2.5 px-3 font-semibold text-[var(--theme-text-title)]">
                {{ log.operator }}
              </td>
              <td class="py-2.5 px-3 text-[var(--theme-primary)]">
                {{ log.device_name }}
              </td>
              <td class="py-2.5 px-4 font-bold text-[var(--theme-text-title)] truncate max-w-[220px]" :title="log.command">
                <code>{{ log.command }}</code>
              </td>
              <td class="py-2.5 px-3">
                <span
                  class="px-2 py-0.5 rounded text-[10px] font-bold"
                  :class="getVerdictBadgeClass(log.verdict)"
                >
                  {{ log.verdict }}
                </span>
              </td>
              <td class="py-2.5 px-2 text-[var(--theme-text-muted)]">
                {{ log.duration_ms }}ms
              </td>
              <td class="py-2.5 px-3 truncate max-w-[140px] text-[var(--theme-text-muted)]" :title="log.sha256">
                {{ log.sha256 || 'N/A' }}
              </td>
              <td class="py-2.5 px-3 text-right font-sans">
                <button
                  v-if="log.recording_id"
                  @click="openReplay(log)"
                  class="px-2.5 py-1 rounded text-xs font-medium text-[var(--theme-primary)] hover:bg-[var(--theme-primary-bg)] border border-[var(--theme-primary-border)] transition-colors"
                >
                  回放 .cast
                </button>
                <span v-else class="text-[10px] text-[var(--theme-text-muted)]">只读日志</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 录像回放与存证核验抽屉 / 模态框 -->
    <div
      v-if="selectedLog"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4"
    >
      <div class="w-full max-w-2xl p-6 rounded-3xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl flex flex-col gap-4 animate-decision-pop">
        <div class="flex items-center justify-between pb-2 border-b border-[var(--theme-border)]">
          <div class="flex items-center gap-2">
            <h3 class="font-bold text-sm text-[var(--theme-text-title)]">Asciinema v2 会话流存证核验</h3>
            <span class="font-mono text-xs text-[var(--theme-primary)]">[{{ selectedLog.recording_id }}]</span>
          </div>
          <button
            @click="selectedLog = null"
            class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg"
          >
            ✕
          </button>
        </div>

        <div class="grid grid-cols-2 gap-3 p-3 rounded-xl bg-[var(--theme-border-subtle)] text-xs font-mono">
          <div>操作人员: {{ selectedLog.operator }}</div>
          <div>目标设备: {{ selectedLog.device_name }}</div>
          <div>时间戳: {{ selectedLog.timestamp }}</div>
          <div>耗时: {{ selectedLog.duration_ms }}ms</div>
          <div class="col-span-2 truncate">SHA-256 存证: {{ selectedLog.sha256 }}</div>
        </div>

        <!-- 模拟回放控制台视图 -->
        <div class="p-4 rounded-2xl bg-[var(--theme-bg-terminal)] text-[var(--theme-text-code)] font-mono text-xs flex flex-col gap-2 min-h-[160px]">
          <div class="text-[10px] text-gray-500">// Asciinema Stream Header: {"version": 2, "width": 80, "height": 24}</div>
          <div class="text-emerald-400">[0.001s] admin@{{ selectedLog.device_name }}# {{ selectedLog.command }}</div>
          <div v-if="selectedLog.verdict === 'BLOCK'" class="text-red-400">
            [0.004s] [hzrukaze Cockpit] CRITICAL DEFUSAL: Command blocked by active security rule!
            <br>[0.005s] ^C
          </div>
          <div v-else class="text-gray-300">
            [0.008s] Command dispatched with exit_code: 0
          </div>
        </div>

        <div class="flex items-center justify-end pt-2">
          <button
            @click="selectedLog = null"
            class="px-4 py-2 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] text-white hover:bg-[var(--theme-primary-hover)] transition-all"
          >
            完成核验
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useAuditStore } from "../stores/auditStore";
import type { AuditRecordItem } from "../services/mockData";

const auditStore = useAuditStore();
const selectedLog = ref<AuditRecordItem | null>(null);

function getVerdictBadgeClass(verdict: string) {
  if (verdict === "BLOCK") return "bg-red-100 text-red-700 border border-red-200";
  if (verdict === "REQUIRE_APPROVAL") return "bg-amber-100 text-amber-800 border border-amber-200";
  return "bg-emerald-100 text-emerald-700 border border-emerald-200";
}

function openReplay(log: AuditRecordItem) {
  selectedLog.value = log;
}

onMounted(() => {
  if (auditStore.logs.length === 0) {
    auditStore.fetchLogs();
  }
});
</script>
