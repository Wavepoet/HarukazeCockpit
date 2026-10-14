<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与 Tag 搜索栏 (严格对照 dio 中的 tag 搜索功能规划) -->
    <div class="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0 gap-4">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('logs.title') }}</h1>
      </div>

      <!-- Tag 快捷搜索过滤输入框 -->
      <div class="flex items-center gap-2">
        <div class="relative w-72">
          <input
            v-model="searchTag"
            type="text"
            :placeholder="t('logs.searchPlaceholder')"
            class="w-full px-3.5 py-1.5 pl-8 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-mono"
          />
          <svg class="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--theme-text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
        </div>
      </div>
    </div>

    <!-- 3 大仓库切换子 Tab (日志仓库、报告仓库、检查器检查日志) -->
    <div class="mt-4 flex items-center gap-2 border-b border-[var(--theme-border-subtle)] pb-2 flex-shrink-0">
      <button
        v-for="tab in repoTabs"
        :key="tab.id"
        @click="activeRepoTab = tab.id"
        class="px-4 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2"
        :class="activeRepoTab === tab.id ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-sm' : 'text-[var(--theme-text-body)] hover:bg-[var(--theme-bg-card)] hover:text-[var(--theme-text-title)]'"
      >
        <span>{{ tab.label }}</span>
        <span class="px-1.5 py-0.2 rounded-full text-[10px] font-mono" :class="activeRepoTab === tab.id ? 'bg-[var(--theme-primary-text)] text-[var(--theme-primary)]' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]'">
          {{ tab.count }}
        </span>
      </button>
    </div>

    <!-- 仓库内容区域 -->
    <div class="mt-4 flex-1 min-h-0 overflow-y-auto pr-1">
      <!-- 1. 日志仓库 (Log Repository - 按设备分类、Tag过滤) -->
      <div v-if="activeRepoTab === 'logs'" class="space-y-4">
        <div v-if="filteredLogs.length === 0" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 mx-auto flex items-center justify-center font-bold mb-2">
            ✓
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('logs.emptyLogsTitle') }}</div>
          <p class="text-[11px] max-w-md mx-auto">{{ t('logs.emptyLogsDesc') }}</p>
        </div>

        <div
          v-else
          v-for="log in filteredLogs"
          :key="log.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-3"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ log.deviceName }}</span>
              <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">{{ log.targetIp }}</span>
              <!-- Tags -->
              <span v-for="tag in log.tags" :key="tag" class="px-2 py-0.5 rounded text-[10px] font-bold" :class="getTagBadgeClass(tag)">
                {{ tag }}
              </span>
            </div>
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ log.timestamp }}</span>
          </div>

          <div class="p-3 rounded-xl bg-[var(--theme-bg-terminal)] text-[var(--theme-text-code)] font-mono text-xs">
            <div class="text-[10px] text-gray-400 mb-1">COMMAND & OUTPUT:</div>
            <div><span class="text-[var(--theme-primary)]">&gt;</span> {{ log.command }}</div>
            <div class="text-[11px] text-gray-300 mt-1 whitespace-pre-line">{{ log.output }}</div>
          </div>
        </div>
      </div>

      <!-- 2. 报告仓库 (Report Repository - 巡检/割接报告) -->
      <div v-else-if="activeRepoTab === 'reports'" class="space-y-4">
        <div v-if="filteredReports.length === 0" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] mx-auto flex items-center justify-center font-bold mb-2">
            📄
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('logs.emptyReportsTitle') }}</div>
          <p class="text-[11px] max-w-md mx-auto">{{ t('logs.emptyReportsDesc') }}</p>
        </div>

        <div
          v-else
          v-for="rep in filteredReports"
          :key="rep.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
        >
          <div class="space-y-1.5">
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]">
                {{ rep.type }}
              </span>
              <h3 class="font-bold text-xs text-[var(--theme-text-title)]">{{ rep.title }}</h3>
            </div>
            <p class="text-xs text-[var(--theme-text-muted)]">{{ rep.summary }}</p>
            <div class="flex items-center gap-2 pt-1">
              <span v-for="tag in rep.tags" :key="tag" class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                {{ tag }}
              </span>
              <span class="text-[10px] font-mono text-[var(--theme-text-muted)]">{{ t('logs.generatedAt') }} {{ rep.date }}</span>
            </div>
          </div>

          <div class="flex items-center gap-2 flex-shrink-0">
            <button class="px-3.5 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-colors">
              {{ t('logs.viewFullReport') }}
            </button>
            <button class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm transition-colors">
              {{ t('logs.exportReport') }}
            </button>
          </div>
        </div>
      </div>

      <!-- 3. 检查器检查日志 (Inspector Check Logs) -->
      <div v-else class="space-y-4">
        <div v-if="filteredInspectors.length === 0" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] mx-auto flex items-center justify-center font-bold mb-2">
            🔍
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('logs.emptyInspectorsTitle') }}</div>
          <p class="text-[11px] max-w-md mx-auto">{{ t('logs.emptyInspectorsDesc') }}</p>
        </div>

        <div
          v-else
          v-for="ins in filteredInspectors"
          :key="ins.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-2.5"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-accent-bg)] text-[#9c6c22]">
                {{ ins.checkType }}
              </span>
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ ins.ruleName }}</span>
              <span v-for="tag in ins.tags" :key="tag" class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                {{ tag }}
              </span>
            </div>
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ ins.timestamp }}</span>
          </div>

          <div class="flex items-center justify-between text-xs text-[var(--theme-text-body)]">
            <span>{{ t('logs.insTarget') }} <code class="font-mono">{{ ins.targetDevice }}</code></span>
            <span class="font-bold" :class="getVerdictClass(ins.verdict)">{{ t('logs.insVerdict') }} {{ ins.verdict }}</span>
          </div>
          <p class="text-[11px] text-[var(--theme-text-muted)] leading-relaxed">{{ ins.detail }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useAuditStore } from "../stores/auditStore";
import { useI18n } from "../i18n";

const auditStore = useAuditStore();
const { t } = useI18n();

onMounted(() => {
  auditStore.fetchLogs();
});

const activeRepoTab = ref("logs");
const searchTag = ref("");

const repoTabs = computed(() => [
  { id: "logs", label: t("logs.tab.logs"), count: displayLogs.value.length },
  { id: "reports", label: t("logs.tab.reports"), count: displayReports.value.length },
  { id: "inspectors", label: t("logs.tab.inspectors"), count: displayInspectors.value.length },
]);

const displayLogs = computed(() => {
  return auditStore.logs.map((al) => ({
    id: String(al.id),
    deviceName: al.device_name || `Asset #${al.id}`,
    targetIp: al.operator,
    tags: [
      `#${al.verdict.toLowerCase()}`,
      `#${al.risk_level.toLowerCase()}`,
      al.sha256 ? `#${al.sha256.substring(0, 12)}` : "#audit",
    ],
    command: al.command,
    output: `[裁决结果: ${al.verdict}] 响应耗时: ${al.duration_ms}ms | 操作员: ${al.operator} | 校验哈希: ${al.sha256 || 'N/A'}`,
    timestamp: al.timestamp,
  }));
});

interface ReportItem {
  id: string;
  type: string;
  title: string;
  summary: string;
  tags: string[];
  date: string;
}

interface InspectorItem {
  id: string;
  checkType: string;
  ruleName: string;
  tags: string[];
  timestamp: string;
  targetDevice: string;
  verdict: string;
  detail: string;
}

const displayReports = computed<ReportItem[]>(() => []);
const displayInspectors = computed<InspectorItem[]>(() => []);

const filteredLogs = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayLogs.value;
  if (!q) return source;
  return source.filter(
    (l) =>
      l.deviceName.toLowerCase().includes(q) ||
      l.tags.some((t) => t.toLowerCase().includes(q)) ||
      l.command.toLowerCase().includes(q)
  );
});

const filteredReports = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayReports.value;
  if (!q) return source;
  return source.filter(
    (r) =>
      r.title.toLowerCase().includes(q) ||
      r.tags.some((t) => t.toLowerCase().includes(q))
  );
});

const filteredInspectors = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayInspectors.value;
  if (!q) return source;
  return source.filter(
    (i) =>
      i.ruleName.toLowerCase().includes(q) ||
      i.tags.some((t) => t.toLowerCase().includes(q))
  );
});

function getTagBadgeClass(tag: string) {
  const lower = tag.toLowerCase();
  if (lower.includes('allow') || lower.includes('pass') || lower.includes('ok')) {
    return 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20';
  }
  if (lower.includes('block') || lower.includes('fail') || lower.includes('critical')) {
    return 'bg-rose-500/10 text-rose-500 border border-rose-500/20';
  }
  if (lower.includes('approval') || lower.includes('warn') || lower.includes('high')) {
    return 'bg-amber-500/10 text-amber-500 border border-amber-500/20';
  }
  return 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]';
}

function getVerdictClass(verdict: string) {
  const v = (verdict || '').toUpperCase();
  if (v.includes('PASS') || v.includes('ALLOW') || v.includes('OK')) {
    return 'text-emerald-500';
  }
  if (v.includes('FAIL') || v.includes('BLOCK') || v.includes('VIOLATION')) {
    return 'text-rose-500';
  }
  return 'text-amber-500';
}
</script>
