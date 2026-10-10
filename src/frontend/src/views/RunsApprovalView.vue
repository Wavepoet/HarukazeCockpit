<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">执行流与审批中心</h1>
        <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
          Temporal 分布式 Saga 长任务流水线追踪、防漂移二次核验与操作员前置确认门禁
        </p>
      </div>

      <div class="flex items-center gap-2">
        <button
          @click="startSseSimulation"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] hover:text-white border border-[var(--theme-primary-border)] transition-all flex items-center gap-1.5"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="23 4 23 10 17 10"></polyline>
            <polyline points="1 20 1 14 7 14"></polyline>
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
          </svg>
          <span>触发 SSE 实时推流演练</span>
        </button>
      </div>
    </div>

    <!-- 主工作区：左侧工单列表 + 右侧流水线与审批详情 -->
    <div class="flex-1 grid grid-cols-12 gap-6 pt-4 overflow-hidden">
      <!-- 1. 左侧工作流工单列表 (4列) -->
      <div class="col-span-4 flex flex-col gap-3 overflow-y-auto pr-1">
        <div
          v-for="run in workflowStore.runs"
          :key="run.id"
          @click="workflowStore.activeRunId = run.id"
          class="p-4 rounded-2xl border transition-all cursor-pointer flex flex-col gap-2.5"
          :class="workflowStore.activeRun?.id === run.id ? 'bg-[var(--theme-bg-card)] border-[var(--theme-primary)] shadow-[var(--theme-shadow)]' : 'bg-[var(--theme-bg-card)]/70 border-[var(--theme-border)] hover:border-[var(--theme-primary-border)]'"
        >
          <div class="flex items-center justify-between">
            <span class="font-mono text-[10px] text-[var(--theme-text-muted)]">{{ run.trace_id }}</span>
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold"
              :class="getStatusBadgeClass(run.status)"
            >
              {{ run.status }}
            </span>
          </div>

          <h3 class="font-bold text-xs text-[var(--theme-text-title)] line-clamp-1">{{ run.name }}</h3>

          <div class="flex items-center justify-between text-[11px] text-[var(--theme-text-muted)] font-mono">
            <span>{{ run.target_device }}</span>
            <span>{{ run.created_at.split(' ')[1] }}</span>
          </div>
        </div>
      </div>

      <!-- 2. 右侧流水线时序图与审批卡片 (8列) -->
      <div class="col-span-8 flex flex-col gap-4 overflow-y-auto pr-1" v-if="workflowStore.activeRun">
        <!-- 基础元数据横幅 -->
        <div class="p-4 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] flex items-center justify-between shadow-[var(--theme-shadow-sm)]">
          <div>
            <div class="flex items-center gap-2">
              <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ workflowStore.activeRun.name }}</span>
              <span class="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                Trace: {{ workflowStore.activeRun.trace_id }}
              </span>
            </div>
            <div class="text-[11px] text-[var(--theme-text-muted)] mt-1">
              发起人：{{ workflowStore.activeRun.operator }} ｜ 目标资产：{{ workflowStore.activeRun.target_device }}
            </div>
          </div>

          <!-- 回滚确认按键 (当发生故障或待回退时) -->
          <button
            @click="showRollbackModal = true"
            class="px-3 py-1.5 rounded-lg text-xs font-semibold text-[var(--theme-danger)] hover:bg-[var(--theme-danger-bg)] border border-[var(--theme-danger-border)] transition-all flex items-center gap-1.5"
          >
            <span>触发级联逆向回滚</span>
          </button>
        </div>

        <!-- Saga 时序步进流水线图 (Horizontal Timeline) -->
        <div class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)] flex flex-col gap-4">
          <h4 class="text-xs font-bold text-[var(--theme-text-title)] uppercase tracking-wider">
            Temporal Saga 工作流节点流转状态
          </h4>

          <div class="flex items-start justify-between relative py-2">
            <template v-for="(step, idx) in workflowStore.activeRun.steps" :key="step.name">
              <!-- 节点圆点与文本 -->
              <div class="flex flex-col items-center gap-2 relative z-10 flex-shrink-0 text-center">
                <div
                  class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs transition-all shadow-sm"
                  :class="[getStepNodeClass(step.status), step.status === 'completed' ? 'node-pop-anim' : '']"
                >
                  <span v-if="step.status === 'completed'">✓</span>
                  <span v-else-if="step.status === 'running'" class="animate-spin text-sm">↻</span>
                  <span v-else-if="step.status === 'failed'">✕</span>
                  <span v-else-if="step.status === 'suspended'">!</span>
                  <span v-else>{{ idx + 1 }}</span>
                </div>
                <div class="flex flex-col">
                  <span
                    class="text-xs transition-colors"
                    :class="getStepNameClass(step.status)"
                  >
                    {{ step.name }}
                  </span>
                  <span class="text-[10px] text-[var(--theme-text-muted)] max-w-[120px] truncate" :title="step.detail">{{ step.detail }}</span>
                </div>
              </div>

              <!-- 步骤间连接线条 (带从左向右展开动效) -->
              <div
                v-if="idx < workflowStore.activeRun.steps.length - 1"
                class="step-pipeline-connector mt-[14.5px]"
              >
                <div
                  v-if="getConnectorInfo(idx, workflowStore.activeRun.steps).type !== 'pending'"
                  class="step-connector-bar"
                  :style="{
                    background: getConnectorInfo(idx, workflowStore.activeRun.steps).gradient || getConnectorInfo(idx, workflowStore.activeRun.steps).color,
                    animationDelay: `${getConnectorInfo(idx, workflowStore.activeRun.steps).delay}ms`
                  }"
                ></div>
              </div>
            </template>
          </div>
        </div>

        <!-- 待审批工单门禁卡片 (若存在待审批) -->
        <div
          v-if="workflowStore.activeRun.pending_approval"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-danger-border)] shadow-md flex flex-col gap-3"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="w-2.5 h-2.5 rounded-full bg-[var(--theme-danger)] animate-ping"></span>
              <span class="font-bold text-sm text-[var(--theme-danger)]">生产安全拦截门禁待处理 (Approval Gate)</span>
            </div>
            <span class="px-2 py-0.5 rounded text-[11px] font-bold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]">
              {{ workflowStore.activeRun.pending_approval.risk_level }} 风险
            </span>
          </div>

          <p class="text-xs text-[var(--theme-text-body)] leading-relaxed">
            {{ workflowStore.activeRun.pending_approval.reason }}
          </p>

          <div class="p-3 rounded-xl bg-[var(--theme-bg-terminal)] text-white font-mono text-xs overflow-x-auto">
            <div class="text-[10px] text-gray-400 mb-1">PROPOSED EXECUTION BUFFER:</div>
            <pre class="text-[11px] text-[var(--theme-text-code)]">{{ workflowStore.activeRun.pending_approval.command }}</pre>
          </div>

          <div class="flex items-center justify-end gap-3 pt-2">
            <button
              @click="workflowStore.rejectGate(workflowStore.activeRun.id)"
              class="px-4 py-2 rounded-xl text-xs font-semibold text-[var(--theme-danger)] hover:bg-[var(--theme-danger-bg)] border border-[var(--theme-danger-border)] transition-colors"
            >
              驳回操作 (Reject)
            </button>
            <button
              @click="workflowStore.approveGate(workflowStore.activeRun.id)"
              class="px-5 py-2 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-md transition-all flex items-center gap-1.5"
            >
              <span>核准并放行 (Pass)</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 级联逆向回滚前置确认模态框 (Modal) -->
    <div
      v-if="showRollbackModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4"
    >
      <div class="w-full max-w-md p-6 rounded-3xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl flex flex-col gap-4 animate-decision-pop">
        <div class="flex items-center gap-3 text-[var(--theme-danger)]">
          <div class="w-10 h-10 rounded-2xl bg-[var(--theme-danger-bg)] flex items-center justify-center font-bold text-lg">
            ⚠
          </div>
          <div>
            <h3 class="font-bold text-sm text-[var(--theme-text-title)]">操作员前置确认：级联逆向回滚</h3>
            <p class="text-xs text-[var(--theme-text-muted)]">严禁盲目自动回滚，请核验环境基线快照</p>
          </div>
        </div>

        <div class="text-xs text-[var(--theme-text-body)] leading-relaxed space-y-2 p-3 rounded-xl bg-[var(--theme-border-subtle)]">
          <p><strong>回退策略优先级</strong>：优先下发整机 <code>configure replace</code> 覆盖；失败时降级调用沙箱提取 <code>no</code> 逆向补偿脚本。</p>
          <p class="font-mono text-[10px] text-[var(--theme-text-muted)]">快照哈希锚点: {{ (workflowStore.activeRun as any)?.snapshot_diff_ref || (workflowStore.activeRun?.trace_id ? 'sha256:' + workflowStore.activeRun.trace_id.substring(0, 16) : '基线配置已锁定') }}</p>
        </div>

        <div class="flex items-center justify-end gap-2 pt-2">
          <button
            @click="showRollbackModal = false"
            class="px-4 py-2 rounded-xl text-xs font-medium text-[var(--theme-text-muted)] hover:bg-[var(--theme-border)] transition-colors"
          >
            取消
          </button>
          <button
            @click="executeRollback"
            class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-danger)] hover:bg-[var(--theme-danger-hover)] text-white shadow-md transition-all"
          >
            确认启动补偿回退
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useWorkflowStore } from "../stores/workflowStore";
import { WorkflowEventStream, type SseProgressEvent } from "../api/sse";
import type { WorkflowStep } from "../types/models";

const workflowStore = useWorkflowStore();
const showRollbackModal = ref(false);

function getStatusBadgeClass(status: string) {
  if (status === "SUSPENDED_APPROVAL") return "bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)]";
  if (status === "COMPLETED") return "bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]";
  if (status === "RUNNING") return "bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)]";
  if (status === "REVERTED") return "bg-gray-100 text-gray-700";
  return "bg-gray-100 text-gray-500";
}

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


function executeRollback() {
  if (workflowStore.activeRun) {
    workflowStore.confirmRollback(workflowStore.activeRun.id);
  }
  showRollbackModal.value = false;
}

function startSseSimulation() {
  if (!workflowStore.activeRun) return;
  const stream = new WorkflowEventStream(
    workflowStore.activeRun.trace_id,
    (event: SseProgressEvent) => {
      const run = workflowStore.activeRun;
      if (!run) return;
      const matched = run.steps.find((s: WorkflowStep) => s.name.includes(event.step));
      if (matched) {
        matched.status = event.status;
        matched.detail = event.detail;
      }
    },
    (finishStatus: string) => {
      if (workflowStore.activeRun) {
        workflowStore.activeRun.status = finishStatus as any;
      }
    }
  );
  stream.start();
}
</script>
