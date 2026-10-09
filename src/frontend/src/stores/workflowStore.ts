import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { api } from "../api/client";
import type { WorkflowRunItem } from "../services/mockData";

export const useWorkflowStore = defineStore("workflow", () => {
  const runs = ref<WorkflowRunItem[]>([]);
  const loading = ref(false);
  const activeRunId = ref<string>("");

  const pendingApprovalsCount = computed(() => {
    return runs.value.filter((r) => r.status === "SUSPENDED_APPROVAL").length;
  });

  const activeRun = computed(() => {
    return runs.value.find((r) => r.id === activeRunId.value) || runs.value[0] || null;
  });

  async function fetchRuns() {
    loading.value = true;
    try {
      runs.value = await api.getRuns();
      if (!activeRunId.value && runs.value.length > 0) {
        activeRunId.value = runs.value[0].id;
      }
    } finally {
      loading.value = false;
    }
  }

  async function approveGate(runId: string) {
    const target = runs.value.find((r) => r.id === runId);
    if (!target || !target.pending_approval) return;
    const apprId = target.pending_approval.approval_id;
    await api.approveGate(apprId);

    // 状态更新为执行中，并点亮节点
    target.status = "RUNNING";
    target.pending_approval = undefined;
    const step3 = target.steps[2];
    if (step3) {
      step3.status = "completed";
      step3.detail = "已审批核准 (Pass)";
    }
    const step4 = target.steps[3];
    if (step4) {
      step4.status = "running";
      step4.detail = "配置指令下发中...";
    }
  }

  async function rejectGate(runId: string) {
    const target = runs.value.find((r) => r.id === runId);
    if (!target || !target.pending_approval) return;
    const apprId = target.pending_approval.approval_id;
    await api.rejectGate(apprId);

    target.status = "FAILED";
    target.pending_approval = undefined;
    const step3 = target.steps[2];
    if (step3) {
      step3.status = "failed";
      step3.detail = "已人工驳回阻断 (REJECTED)";
    }
  }

  async function confirmRollback(runId: string) {
    const target = runs.value.find((r) => r.id === runId);
    if (!target) return;
    await api.confirmRollback(runId);
    target.status = "REVERTED";
    const lastStep = target.steps[target.steps.length - 1];
    if (lastStep) {
      lastStep.status = "completed";
      lastStep.detail = "整机配置覆盖回滚成功 (SHA匹配通过)";
    }
  }

  return {
    runs,
    loading,
    activeRunId,
    activeRun,
    pendingApprovalsCount,
    fetchRuns,
    approveGate,
    rejectGate,
    confirmRollback,
  };
});
