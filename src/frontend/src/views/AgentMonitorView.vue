<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与三态子 Tab 切换 (流程界面、警告界面、人工修改审核界面) -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0 gap-3">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('monitor.title') }}</h1>
      </div>

      <!-- 子 Tab 切换胶囊 -->
      <div class="flex items-center gap-1.5 p-1 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm">
        <button
          v-for="subTab in subTabs"
          :key="subTab.id"
          @click="activeSubTab = subTab.id"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5"
          :class="activeSubTab === subTab.id ? 'bg-[var(--theme-primary)] text-white shadow-sm' : 'text-[var(--theme-text-body)] hover:text-[var(--theme-text-title)]'"
        >
          <span>{{ subTab.label }}</span>
          <span
            v-if="subTab.badge && subTab.badge > 0"
            class="px-1.5 py-0.2 rounded-full text-[10px] font-bold"
            :class="activeSubTab === subTab.id ? 'bg-white text-[var(--theme-primary)]' : 'bg-[var(--theme-danger)] text-white'"
          >
            {{ subTab.badge }}
          </span>
        </button>
      </div>
    </div>

    <!-- 主工作区内容 -->
    <div class="mt-6 flex-1 min-h-0 overflow-y-auto pr-1">
      <!-- 1. 流程界面 (Temporal Saga 工作流执行流水) -->
      <div v-if="activeSubTab === 'workflow'" :key="activeSubTab" class="space-y-6">
        <div v-if="!activeRun" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-[var(--theme-border-subtle)] mx-auto flex items-center justify-center text-[var(--theme-text-title)] font-bold mb-2">
            ✓
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('monitor.emptyRunsTitle') }}</div>
          <p class="text-[11px] max-w-md mx-auto">{{ t('monitor.emptyRunsDesc') }}</p>
        </div>

        <div v-else class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-6">
          <div class="flex items-center justify-between">
            <div>
              <span class="text-xs font-mono px-2.5 py-1 rounded bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                Trace: {{ activeRun.trace_id }}
              </span>
              <h2 class="text-base font-bold text-[var(--theme-text-title)] mt-2">
                {{ activeRun.name }}
              </h2>
            </div>
            <span class="warm-tag warm-tag-teal">
              {{ t('monitor.sseSync', { status: activeRun.status }) }}
            </span>
          </div>

          <!-- 步骤节点流水线 (Step Pipeline: 多彩状态 + 从左向右展开连线动效) -->
          <div class="py-4 overflow-x-auto">
            <div class="flex items-start justify-between min-w-[620px] px-2">
              <template v-for="(step, idx) in activeRunSteps" :key="step.name || idx">
                <!-- 节点圆点与文本 -->
                <div class="flex flex-col items-center gap-2 relative z-10 flex-shrink-0 text-center">
                  <div
                    class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs transition-all"
                    :class="[getStepNodeClass(step.status), step.status === 'completed' ? 'node-pop-anim' : '']"
                  >
                    <span v-if="step.status === 'completed'">✓</span>
                    <span v-else-if="step.status === 'running'" class="animate-spin text-sm">↻</span>
                    <span v-else-if="step.status === 'failed'">✕</span>
                    <span v-else-if="step.status === 'suspended'">!</span>
                    <span v-else>{{ idx + 1 }}</span>
                  </div>
                  <span
                    class="text-xs max-w-[110px] truncate transition-colors"
                    :class="getStepNameClass(step.status)"
                    :title="step.name"
                  >
                    {{ step.name }}
                  </span>
                  <span
                    class="text-[10px] font-mono"
                    :class="getStepDurationClass(step.status)"
                  >
                    {{ step.duration_ms ? step.duration_ms + 'ms' : (step.detail || step.status) }}
                  </span>
                </div>

                <!-- 步骤间连接线条 (带从左到右伸展开来动效) -->
                <div
                  v-if="idx < activeRunSteps.length - 1"
                  class="step-pipeline-connector mt-[14.5px]"
                >
                  <div
                    v-if="getConnectorInfo(idx, activeRunSteps).type !== 'pending'"
                    class="step-connector-bar"
                    :style="{
                      background: getConnectorInfo(idx, activeRunSteps).gradient || getConnectorInfo(idx, activeRunSteps).color,
                      animationDelay: `${getConnectorInfo(idx, activeRunSteps).delay}ms`
                    }"
                  ></div>
                </div>
              </template>
            </div>
          </div>

          <!-- 分布式 Saga 现场状态备忘 -->
          <div class="p-4 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs space-y-2">
            <div class="font-bold text-[var(--theme-text-title)] flex items-center gap-1.5">
              <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)]"></span>
              {{ t('monitor.sagaTitle') }}
            </div>
            <div class="text-[var(--theme-text-muted)] leading-relaxed">
              {{ t('monitor.sagaDesc') }}
            </div>
          </div>
        </div>
      </div>

      <!-- 2. 警告界面 (实时异常与高危阻断事件聚合) -->
      <div v-else-if="activeSubTab === 'alerts'" class="space-y-4">
        <div v-if="securityAlerts.length === 0" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs space-y-2">
          <div class="w-10 h-10 rounded-full bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] mx-auto flex items-center justify-center font-bold mb-2">
            ✓
          </div>
          <div class="font-bold text-sm text-[var(--theme-text-title)]">{{ t('monitor.emptyAlertsTitle') }}</div>
          <p class="text-[11px] max-w-md mx-auto">{{ t('monitor.emptyAlertsDesc') }}</p>
        </div>

        <div
          v-else
          v-for="alert in securityAlerts"
          :key="alert.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
        >
          <div class="space-y-1.5">
            <div class="flex items-center gap-2">
              <span
                class="px-2 py-0.5 rounded text-[10px] font-bold"
                :class="alert.level === 'P0' ? 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)]' : 'bg-[var(--theme-accent-bg)] text-[#9c6c22]'"
              >
                {{ t('monitor.severeAlert', { level: alert.level }) }}
              </span>
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ alert.ruleName }}</span>
              <span class="text-[11px] font-mono text-[var(--theme-text-muted)]">{{ alert.target }}</span>
            </div>
            <div class="text-xs text-[var(--theme-text-body)]">
              {{ t('monitor.matchedRule') }}<code class="font-mono text-[var(--theme-danger)] bg-[var(--theme-border-subtle)] px-1.5 py-0.5 rounded">{{ alert.matchedCommand }}</code>
            </div>
            <p class="text-[11px] text-[var(--theme-text-muted)]">{{ alert.detail }}</p>
          </div>

          <div class="flex items-center gap-2 flex-shrink-0">
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ alert.timestamp }}</span>
            <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]">
              {{ t('monitor.blocked') }}
            </span>
          </div>
        </div>
      </div>

      <!-- 3. 人工修改与人工审核页面 (挂起任务详情、参数覆盖、终审放行) -->
      <div v-else class="space-y-6">
        <div
          v-for="run in pendingRuns"
          :key="run.id"
          class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4"
        >
          <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
            <div>
              <div class="flex items-center gap-2">
                <span class="text-xs font-bold text-[var(--theme-danger)]">{{ t('monitor.needReview') }}</span>
                <span class="text-sm font-bold text-[var(--theme-text-title)]">{{ run.name }}</span>
                <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]">
                  {{ run.pending_approval?.risk_level || 'CRITICAL' }}
                </span>
              </div>
              <div class="text-xs text-[var(--theme-text-muted)] mt-1 font-mono">
                {{ t('monitor.targetDevice') }} {{ run.target_device }} | {{ t('monitor.matchedRuleLabel') }} {{ run.pending_approval?.matched_rule || 'CMD-NET-003' }}
              </div>
            </div>
            <div class="text-xs font-mono text-[var(--theme-text-muted)]">{{ t('monitor.holdTime') }} {{ run.pending_approval?.requested_at || '刚刚' }}</div>
          </div>

          <!-- 待执行命令草案 (支持操作员人工查看与参数修改) -->
          <div class="space-y-2">
            <div class="flex items-center justify-between text-xs font-semibold text-[var(--theme-text-title)]">
              <span>{{ t('monitor.draftLabel') }}</span>
              <span class="text-[11px] text-[var(--theme-text-muted)] font-normal">{{ t('monitor.draftHint') }}</span>
            </div>
            <textarea
              v-model="editableCommands[run.id]"
              rows="4"
              class="w-full p-3.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] font-mono text-xs text-[var(--theme-text-title)] leading-relaxed focus:outline-none focus:border-[var(--theme-primary)]"
            ></textarea>
          </div>

          <!-- 审批决策按钮组 -->
          <div class="flex items-center justify-end gap-3 pt-2">
            <button
              @click="workflowStore.rejectGate(run.id)"
              class="btn-reject"
            >
              {{ t('monitor.rejectBtn') }}
            </button>
            <button
              @click="workflowStore.approveGate(run.id)"
              class="btn-approve"
            >
              {{ t('monitor.approveBtn') }}
            </button>
          </div>
        </div>

        <div v-if="pendingRuns.length === 0" class="p-12 text-center rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] text-xs">
          {{ t('monitor.emptyPending') }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue";
import { useWorkflowStore } from "../stores/workflowStore";
import { useAuditStore } from "../stores/auditStore";
import { useI18n } from "../i18n";
import type { WorkflowRunItem } from "../types/models";

const workflowStore = useWorkflowStore();
const auditStore = useAuditStore();
const { t } = useI18n();
const activeSubTab = ref("workflow");

onMounted(() => {
  workflowStore.fetchRuns();
  auditStore.fetchLogs();
});

const securityAlerts = computed(() => {
  const blocked = auditStore.logs.filter((l) => l.verdict === "BLOCK" || l.verdict === "REQUIRE_APPROVAL");
  if (blocked.length === 0) return [];
  return blocked.map((l) => ({
    id: `alt-${l.id}`,
    level: l.verdict === "BLOCK" ? "P0" : "P1",
    ruleName: (l as any).matched_rule || (l.verdict === "BLOCK" ? "高危指令阻断规则" : "高危变更审批防线"),
    target: l.device_name || "Device",
    matchedCommand: l.command,
    detail: `由操作员 ${l.operator} 下发的高危操作，经安全防线实时判定为 ${l.verdict}。`,
    timestamp: l.timestamp,
  }));
});

const subTabs = computed(() => [
  { id: "workflow", label: t("monitor.tab.workflow"), badge: 0 },
  { id: "alerts", label: t("monitor.tab.alerts"), badge: securityAlerts.value.length },
  { id: "manual", label: t("monitor.tab.manual"), badge: workflowStore.pendingApprovalsCount },
]);

const activeRun = computed(() => workflowStore.activeRun);

const activeRunSteps = computed(() => {
  return activeRun.value?.steps || [];
});

const pendingRuns = computed(() => {
  return workflowStore.runs.filter(
    (r) => r.status === "SUSPENDED_APPROVAL" && r.pending_approval
  );
});

const editableCommands = ref<Record<string, string>>({});

watch(
  pendingRuns,
  (runs: WorkflowRunItem[]) => {
    runs.forEach((r: WorkflowRunItem) => {
      if (!editableCommands.value[r.id] && r.pending_approval?.command) {
        editableCommands.value[r.id] = r.pending_approval.command;
      }
    });
  },
  { immediate: true, deep: true }
);

function getStepNodeClass(status: string) {
  if (status === "completed") {
    // 正常完成：鲜明绿色
    return "bg-[#10b981] text-white shadow-md shadow-emerald-500/30 border-2 border-[#10b981]";
  }
  if (status === "running") {
    // 进行中：鲜明黄色，带动态脉冲光晕
    return "bg-[#f59e0b] text-white border-2 border-[#fbbf24] active-step-pulse";
  }
  if (status === "failed") {
    // 错误：鲜明红色
    return "bg-[#ef4444] text-white shadow-md shadow-rose-500/30 border-2 border-[#ef4444]";
  }
  if (status === "suspended") {
    // 审批挂起：橙色/珊瑚红
    return "bg-[#f97316] text-white shadow-md shadow-orange-500/30 border-2 border-[#fb923c] animate-pulse";
  }
  // 等待中 / 未开始：浅灰
  return "bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] border border-[var(--theme-border)]";
}

function getStepNameClass(status: string) {
  if (status === "completed") return "text-[#10b981] font-semibold";
  if (status === "running") return "text-[#d97706] font-bold";
  if (status === "failed") return "text-[#ef4444] font-bold";
  if (status === "suspended") return "text-[#ea580c] font-semibold";
  return "text-[var(--theme-text-title)]";
}

function getStepDurationClass(status: string) {
  if (status === "completed") return "text-[#10b981]/80";
  if (status === "running") return "text-[#d97706]";
  if (status === "failed") return "text-[#ef4444]";
  return "text-[var(--theme-text-muted)]";
}

function getConnectorInfo(idx: number, steps: any[]) {
  const current = steps[idx];
  const next = steps[idx + 1];
  if (!current || !next) return { type: "pending", color: "transparent", delay: 0 };

  // 已完成到已完成：绿色连线从左往右顺次填充
  if (current.status === "completed" && next.status === "completed") {
    return {
      type: "completed",
      color: "#10b981",
      delay: idx * 220,
    };
  }

  // 从已完成通往当前最新进行中（running 或 suspended）节点：绿色过渡到黄色/橙色的渐变伸展动画
  if (current.status === "completed" && (next.status === "running" || next.status === "suspended")) {
    return {
      type: "active",
      gradient: next.status === "running"
        ? "linear-gradient(90deg, #10b981 0%, #f59e0b 100%)"
        : "linear-gradient(90deg, #10b981 0%, #f97316 100%)",
      delay: idx * 220,
    };
  }

  // 从已完成通往失败节点：绿色过渡到红色的渐变伸展
  if (current.status === "completed" && next.status === "failed") {
    return {
      type: "failed",
      gradient: "linear-gradient(90deg, #10b981 0%, #ef4444 100%)",
      delay: idx * 220,
    };
  }

  return {
    type: "pending",
    color: "transparent",
    delay: 0,
  };
}
</script>

