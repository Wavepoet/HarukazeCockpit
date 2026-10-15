<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与模块化操作栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('dashboard.title') }}</h1>
      </div>

      <!-- 模块化仪表管理工具 -->
      <div class="flex items-center gap-2.5">
        <button
          @click="showAddWidgetModal = true"
          class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-[var(--theme-primary-text)] shadow-sm flex items-center gap-1.5 transition-all"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          <span>{{ t('dashboard.addWidget') }}</span>
        </button>
      </div>
    </div>

    <!-- 模块化网格区域 (Modular Widgets Grid) -->
    <div class="mt-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <!-- 指标卡片 1: Agent 编排状态 -->
      <div class="interactive-card p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between cursor-default">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold text-[var(--theme-text-muted)]">
            {{ settingsStore.agentMode === 'single' ? t('dashboard.stat.agentSingle') : t('dashboard.stat.agentDual') }}
          </span>
          <span class="w-2.5 h-2.5 rounded-full bg-[var(--theme-primary)] animate-pulse"></span>
        </div>
        <div class="my-3 flex items-baseline gap-2">
          <span class="text-2xl font-bold text-[var(--theme-text-title)]">
            {{ settingsStore.agentMode === 'single' ? '1 / 1' : '2 / 2' }}
          </span>
          <span class="text-xs font-semibold text-[var(--theme-primary)]">
            {{ settingsStore.agentMode === 'single' ? t('dashboard.stat.singleOnline') : t('dashboard.stat.dualOnline') }}
          </span>
        </div>
        <div class="flex items-center justify-between pt-2 border-t border-[var(--theme-border-subtle)] text-[11px] text-[var(--theme-text-muted)]">
          <template v-if="settingsStore.agentMode === 'single'">
            <span>{{ t('dashboard.stat.singleSub').split('|')[0].trim() }}</span>
            <span>{{ t('dashboard.stat.singleSub').split('|')[1].trim() }}</span>
          </template>
          <template v-else>
            <span>{{ t('dashboard.stat.dualSub').split('|')[0].trim() }}</span>
            <span>{{ t('dashboard.stat.dualSub').split('|')[1].trim() }}</span>
          </template>
        </div>
      </div>

      <!-- 指标卡片 2: 设备总览与连通率 -->
      <div class="interactive-card p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between cursor-default">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold text-[var(--theme-text-muted)]">{{ t('dashboard.stat.devices') }}</span>
          <span class="text-xs font-mono font-bold" :class="connectionRateColorClass">{{ connectionRate }}%</span>
        </div>
        <div class="my-3 flex items-baseline gap-2">
          <span class="text-2xl font-bold text-[var(--theme-text-title)]">{{ deviceStore.devices.length }}</span>
          <span class="text-xs text-[var(--theme-text-muted)]">{{ t('dashboard.stat.agentless') }}</span>
        </div>
        <div class="flex items-center justify-between pt-2 border-t border-[var(--theme-border-subtle)] text-[11px] text-[var(--theme-text-muted)]">
          <span>{{ t('dashboard.stat.sshConn') }}</span>
          <span>{{ t('dashboard.stat.onlineDevices', { count: onlineDeviceCount }) }}</span>
        </div>
      </div>

      <!-- 指标卡片 3: 安全门禁与阻断数 -->
      <div class="interactive-card p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between cursor-default">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold text-[var(--theme-text-muted)]">{{ t('dashboard.stat.pendingApprovals') }}</span>
          <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)]">
            {{ t('dashboard.stat.needReview') }}
          </span>
        </div>
        <div class="my-3 flex items-baseline gap-2">
          <span class="text-2xl font-bold text-[var(--theme-danger)]">{{ workflowStore.pendingApprovalsCount }}</span>
          <span class="text-xs text-[var(--theme-text-muted)]">{{ t('dashboard.stat.highRiskHold') }}</span>
        </div>
        <div class="flex items-center justify-between pt-2 border-t border-[var(--theme-border-subtle)] text-[11px] text-[var(--theme-text-muted)]">
          <span>{{ t('dashboard.stat.allowed', { count: allowedCount }) }}</span>
          <span>{{ t('dashboard.stat.blocked', { count: blockedCount }) }}</span>
        </div>
      </div>

      <!-- 指标卡片 4: 规则防线流水线 -->
      <div class="interactive-card p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between cursor-default">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold text-[var(--theme-text-muted)]">{{ t('dashboard.stat.rules') }}</span>
          <span class="text-xs font-mono font-bold text-[var(--theme-accent)]">Live Guard</span>
        </div>
        <div class="my-3 flex items-baseline gap-2">
          <span class="text-2xl font-bold text-[var(--theme-text-title)]">{{ ruleStore.rules.length }}</span>
          <span class="text-xs text-[var(--theme-text-muted)]">{{ t('dashboard.stat.rulesDesc') }}</span>
        </div>
        <div class="flex items-center justify-between pt-2 border-t border-[var(--theme-border-subtle)] text-[11px] text-[var(--theme-text-muted)]">
          <span>{{ t('dashboard.stat.antiDrift') }}</span>
          <span>{{ t('dashboard.stat.autoComp') }}</span>
        </div>
      </div>
    </div>

    <!-- 中部图表与模块化状态面板 -->
    <div class="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 min-h-0">
      <!-- 模块 1: 实时指令执行吞吐波形 -->
      <div class="lg:col-span-2 p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between">
        <div class="flex items-center justify-between pb-3 border-b border-[var(--theme-border)]">
          <div class="flex items-center gap-2">
            <span class="w-2.5 h-2.5 rounded-full" :class="displayThroughputBars.length > 0 ? 'bg-emerald-500 animate-pulse' : 'bg-gray-400'"></span>
            <span class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('dashboard.chart.title') }}</span>
          </div>
          <span class="text-xs text-[var(--theme-text-muted)] font-mono">{{ throughputStatusText }}</span>
        </div>

        <!-- 空态：Live 模式且无指令执行记录 -->
        <div v-if="displayThroughputBars.length === 0" class="flex-1 flex flex-col justify-center items-center py-12 text-center text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] mx-auto flex items-center justify-center font-bold mb-1">
            ⚡
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('dashboard.chart.emptyTitle') }}</div>
          <p class="text-[11px] text-[var(--theme-text-muted)] max-w-md mx-auto leading-relaxed">
            {{ t('dashboard.chart.emptyDesc') }}
          </p>
        </div>

        <!-- 柱状图/波形 + 极简 Ghost-Tick 坐标系 -->
        <div v-else class="flex-1 flex flex-col justify-center py-3">
          <div class="w-full flex items-stretch gap-2 h-44 px-2 pt-2">
            <!-- 极简 Y 轴刻度 (无贯穿横向虚线干扰，仅微标数值与 3px 刻度线) -->
            <div class="w-10 flex flex-col justify-between items-end pr-1.5 pb-6 text-[10px] font-mono text-[var(--theme-text-muted)] select-none flex-shrink-0">
              <div class="flex items-center gap-1 leading-none" :title="`峰值标尺: ${maxThroughputOps} ops/s`">
                <span>{{ maxThroughputOps }}</span>
                <span class="w-1 h-[1px] bg-[var(--theme-border-subtle)]"></span>
              </div>
              <div class="flex items-center gap-1 leading-none">
                <span>{{ midThroughputOps }}</span>
                <span class="w-1 h-[1px] bg-[var(--theme-border-subtle)]"></span>
              </div>
              <div class="flex items-center gap-1 leading-none">
                <span>0</span>
                <span class="w-1 h-[1px] bg-[var(--theme-border-subtle)]"></span>
              </div>
            </div>

            <!-- 主图柱状波形区 (底部仅一条淡雅基准线) -->
            <div class="flex-1 flex flex-col justify-between min-w-0">
              <div class="flex-1 flex items-end justify-between gap-1.5 sm:gap-2 border-b border-[var(--theme-border-subtle)] pb-1 min-h-0">
                <div
                  v-for="(bucket, idx) in displayThroughputBars"
                  :key="idx"
                  class="flex-1 flex flex-col items-center h-full justify-end group relative cursor-pointer"
                >
                  <!-- 悬浮 Tooltip 气泡 (仅鼠标悬停时浮现，展示吞吐率与延迟) -->
                  <div class="absolute -top-11 left-1/2 -translate-x-1/2 px-2.5 py-1 rounded-lg bg-[var(--theme-bg-terminal)] text-white text-[10px] font-mono whitespace-nowrap shadow-xl pointer-events-none opacity-0 group-hover:opacity-100 transition-all duration-200 z-30 border border-[var(--theme-border-terminal)]">
                    <div class="font-bold text-[var(--theme-primary)]">{{ bucket.rate.toFixed(1) }} ops/s ({{ bucket.ops }} ops)</div>
                    <div class="text-[9px] text-neutral-300">{{ bucket.avgLatency }}ms 延迟</div>
                  </div>

                  <!-- 柱体 -->
                  <div
                    class="w-full rounded-t-md transition-all duration-300"
                    :class="bucket.ops > 0
                      ? 'bg-[var(--theme-primary)]/80 group-hover:bg-[var(--theme-primary)] group-hover:shadow-sm border-t border-[var(--theme-primary-border)]'
                      : 'bg-[var(--theme-border-subtle)]/40 hover:bg-[var(--theme-border-subtle)]'"
                    :style="{ height: `${bucket.heightPercent}%`, minHeight: bucket.ops > 0 ? '4px' : '2px' }"
                  ></div>
                </div>
              </div>

              <!-- X 轴相对时间标尺 -->
              <div class="flex items-center justify-between gap-1.5 sm:gap-2 pt-1.5 text-[10px] text-[var(--theme-text-muted)] font-mono select-none">
                <span
                  v-for="(bucket, idx) in displayThroughputBars"
                  :key="idx"
                  class="flex-1 text-center truncate"
                >
                  {{ bucket.timeLabel }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 模块 2: 已启用自定义仪表模块列表 -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col justify-between">
        <div>
          <div class="flex items-center justify-between pb-3 border-b border-[var(--theme-border)]">
            <span class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('dashboard.widgets.title') }}</span>
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ t('dashboard.widgets.active', { count: displayCustomWidgets.length }) }}</span>
          </div>

          <div v-if="displayCustomWidgets.length === 0" class="py-8 text-center text-xs text-[var(--theme-text-muted)] space-y-1">
            <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('dashboard.widgets.emptyTitle') }}</div>
            <p class="text-[11px] leading-relaxed">{{ t('dashboard.widgets.emptyDesc') }}</p>
          </div>

          <div v-else class="mt-4 space-y-3">
            <div
              v-for="widget in displayCustomWidgets"
              :key="widget.id"
              class="p-3 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] flex items-center justify-between"
            >
              <div>
                <div class="text-xs font-bold text-[var(--theme-text-title)]">{{ widget.title }}</div>
                <div class="text-[11px] text-[var(--theme-text-muted)] mt-0.5">{{ widget.desc }}</div>
              </div>
              <span class="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
                Active
              </span>
            </div>
          </div>
        </div>

        <div class="mt-4 p-3 rounded-xl bg-[var(--theme-border-subtle)] text-[11px] text-[var(--theme-text-muted)] leading-relaxed">
          * 仪表盘支持动态模块化挂载：在设置或代码扩展插件后，可随时向此界面注册自定义设备监控图表。
        </div>
      </div>
    </div>

    <!-- 添加仪表弹窗 Modal (简易轻量交互) -->
    <div
      v-if="showAddWidgetModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm"
    >
      <div class="w-full max-w-md p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl space-y-4 animate-card-enter">
        <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
          <h3 class="text-sm font-bold text-[var(--theme-text-title)]">配置添加新仪表模块</h3>
          <button @click="showAddWidgetModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-sm">✕</button>
        </div>

        <div class="space-y-3 text-xs">
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">模块名称</label>
            <input v-model="newWidgetTitle" type="text" placeholder="如：核心交换机光衰监控" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">功能描述</label>
            <input v-model="newWidgetDesc" type="text" placeholder="如：轮询 10G 上联光模块收发光功率" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>
        </div>

        <div class="flex items-center justify-end gap-2 pt-2 border-t border-[var(--theme-border)]">
          <button @click="showAddWidgetModal = false" class="btn-reject text-xs py-1.5 px-3">取消</button>
          <button @click="handleAddWidget" class="btn-approve text-xs py-1.5 px-4">确认装载</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useWorkflowStore } from "../stores/workflowStore";
import { useAuditStore } from "../stores/auditStore";
import { useRuleStore } from "../stores/ruleStore";
import { useSettingsStore } from "../stores/settingsStore";
import { useI18n } from "../i18n";
import type { AuditRecordItem } from "../types/models";

const deviceStore = useDeviceStore();
const workflowStore = useWorkflowStore();
const auditStore = useAuditStore();
const ruleStore = useRuleStore();
const settingsStore = useSettingsStore();
const { t } = useI18n();

const nowRef = ref(Date.now());
let pollTimer: ReturnType<typeof setInterval> | null = null;
let tickTimer: ReturnType<typeof setInterval> | null = null;

onMounted(() => {
  deviceStore.fetchDevices();
  workflowStore.fetchRuns();
  auditStore.fetchLogs();
  ruleStore.fetchRules();

  // 每 1 秒驱动时间步进，平滑推进 60 秒滑动窗口
  tickTimer = setInterval(() => {
    nowRef.value = Date.now();
  }, 1000);

  // 每 3 秒拉取最新审计与命令执行记录
  pollTimer = setInterval(() => {
    auditStore.fetchLogs();
  }, 3000);
});

onUnmounted(() => {
  if (tickTimer) clearInterval(tickTimer);
  if (pollTimer) clearInterval(pollTimer);
});

const onlineDeviceCount = computed(() => {
  return deviceStore.devices.filter((d) => d.status === "online").length;
});

const connectionRate = computed(() => {
  if (deviceStore.devices.length === 0) return 100;
  return Math.round((onlineDeviceCount.value / deviceStore.devices.length) * 100);
});

const connectionRateColorClass = computed(() => {
  if (connectionRate.value >= 90) return "text-emerald-500";
  if (connectionRate.value >= 70) return "text-amber-500";
  return "text-rose-500";
});

const allowedCount = computed(() => {
  return auditStore.logs.filter((l) => l.verdict === "ALLOW").length;
});

const blockedCount = computed(() => {
  return auditStore.logs.filter((l) => l.verdict === "BLOCK").length;
});

function parseLogTime(log: AuditRecordItem): number {
  if (log.created_at) {
    const t = new Date(log.created_at).getTime();
    if (!isNaN(t)) return t;
  }
  if (log.timestamp) {
    const t = new Date(log.timestamp).getTime();
    if (!isNaN(t)) return t;
  }
  return 0;
}

// 自动对齐时钟偏置（当后端 ISO 时间快于本地客户端时）
const serverTimeOffset = computed(() => {
  if (auditStore.logs.length === 0) return 0;
  let maxTime = 0;
  for (const log of auditStore.logs) {
    const t = parseLogTime(log);
    if (t > maxTime) maxTime = t;
  }
  if (maxTime > 0 && maxTime > Date.now()) {
    return maxTime - Date.now();
  }
  return 0;
});

export interface ThroughputBucket {
  timeLabel: string;
  ops: number;
  rate: number;
  avgLatency: number;
  heightPercent: number;
}

// 计算过去 60 秒内的 12 个 5 秒滑动分桶
const computedBuckets = computed<ThroughputBucket[]>(() => {
  if (auditStore.logs.length === 0) {
    return [];
  }

  const effectiveNow = nowRef.value + serverTimeOffset.value;
  const buckets: Array<{ ops: number; totalLatency: number; timeLabel: string }> = [];

  for (let i = 0; i < 12; i++) {
    const timeLabel = i === 11 ? "Now" : `-${(11 - i) * 5}s`;
    buckets.push({ ops: 0, totalLatency: 0, timeLabel });
  }

  // 映射最近 60s 内的审计日志到对应时间分桶
  for (const log of auditStore.logs) {
    const logTime = parseLogTime(log);
    if (logTime <= 0) continue;
    const diffMs = effectiveNow - logTime;
    if (diffMs >= 0 && diffMs < 60000) {
      const bucketIdx = 11 - Math.floor(diffMs / 5000);
      if (bucketIdx >= 0 && bucketIdx < 12) {
        buckets[bucketIdx].ops += 1;
        buckets[bucketIdx].totalLatency += (log.duration_ms || 10);
      }
    }
  }

  // 峰值吞吐率自适应动态计算 Y 轴缩放
  const rates = buckets.map((b) => b.ops / 5);
  const peakRate = Math.max(...rates, 0);
  const dynamicMax = Math.max(5, Math.ceil(peakRate * 1.25));

  return buckets.map((b) => {
    const rate = b.ops / 5;
    const avgLatency = b.ops > 0 ? Math.round(b.totalLatency / b.ops) : (averageLatency.value || 0);
    // 高度百分比，有操作时保证至少 6% 的可见高度以供悬浮交互
    const heightPercent = dynamicMax > 0
      ? Math.min(100, Math.max(Math.round((rate / dynamicMax) * 100), b.ops > 0 ? 6 : 0))
      : 0;

    return {
      timeLabel: b.timeLabel,
      ops: b.ops,
      rate,
      avgLatency,
      heightPercent,
    };
  });
});

const maxThroughputOps = computed(() => {
  if (computedBuckets.value.length === 0) return 5;
  const peakRate = Math.max(...computedBuckets.value.map((b) => b.rate), 0);
  return Math.max(5, Math.ceil(peakRate * 1.25));
});

const midThroughputOps = computed(() => {
  return Math.round(maxThroughputOps.value / 2);
});

const displayThroughputBars = computed(() => {
  return computedBuckets.value;
});

const currentThroughputRate = computed(() => {
  if (computedBuckets.value.length === 0) return 0;
  return computedBuckets.value[computedBuckets.value.length - 1].rate;
});

const averageLatency = computed(() => {
  if (auditStore.logs.length === 0) return 0;
  const total = auditStore.logs.reduce((acc, l) => acc + (l.duration_ms || 0), 0);
  return Math.round(total / auditStore.logs.length);
});

const throughputStatusText = computed(() => {
  if (auditStore.logs.length === 0) {
    return "待命就绪 (0 ops/s | 延迟: 0ms)";
  }
  return `实时生产 (当前: ${currentThroughputRate.value.toFixed(1)} ops/s | 平均延迟: ${averageLatency.value}ms | 吞吐: ${auditStore.logs.length} ops)`;
});

const userAddedWidgets = ref<Array<{ id: string; title: string; desc: string }>>([]);

const displayCustomWidgets = computed(() => {
  return userAddedWidgets.value;
});

const showAddWidgetModal = ref(false);
const newWidgetTitle = ref("");
const newWidgetDesc = ref("");

function handleAddWidget() {
  if (!newWidgetTitle.value.trim()) return;
  userAddedWidgets.value.push({
    id: `w-${Date.now()}`,
    title: newWidgetTitle.value.trim(),
    desc: newWidgetDesc.value.trim() || "自定义模块指标展示",
  });
  newWidgetTitle.value = "";
  newWidgetDesc.value = "";
  showAddWidgetModal.value = false;
}
</script>
