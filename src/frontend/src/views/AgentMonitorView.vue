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
          :class="activeSubTab === subTab.id ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-sm' : 'text-[var(--theme-text-body)] hover:text-[var(--theme-text-title)]'"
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

          <!-- 待审批挂起警示与快捷核准卡片 -->
          <div
            v-if="activeRun?.status === 'SUSPENDED_APPROVAL'"
            class="p-4 rounded-xl border border-amber-500/30 bg-amber-500/10 flex flex-col sm:flex-row sm:items-center justify-between gap-3 animate-pulse-subtle"
          >
            <div class="flex items-center gap-2.5">
              <span class="text-amber-500 font-bold text-base">⚠️</span>
              <div>
                <div class="text-xs font-bold text-[var(--theme-text-title)]">
                  当前工作流处于人工审批挂起状态 (AWAITING_APPROVAL)
                </div>
                <div class="text-[11px] text-[var(--theme-text-muted)] mt-0.5">
                  目标设备: <span class="font-medium text-[var(--theme-text-title)]">{{ activeRun.target_device }}</span> | 触发规则: <code class="font-mono">{{ activeRun.pending_approval?.matched_rule || 'CMD_APPROVAL_HIGH_RISK' }}</code>
                </div>
              </div>
            </div>
            <div class="flex items-center gap-2 flex-shrink-0">
              <button
                @click="workflowStore.rejectGate(activeRun.id)"
                class="btn-reject !py-1.5 !px-3 text-xs"
              >
                {{ t('monitor.rejectBtn') }}
              </button>
              <button
                @click="workflowStore.approveGate(activeRun.id)"
                class="btn-approve !py-1.5 !px-3 text-xs"
              >
                {{ t('monitor.approveBtn') }}
              </button>
              <button
                @click="activeSubTab = 'manual'"
                class="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] hover:border-[var(--theme-primary)] transition-all"
              >
                修改参数并审核
              </button>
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
          <div class="w-10 h-10 rounded-full bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 mx-auto flex items-center justify-center font-bold mb-2">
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
                :class="alert.level === 'P0' ? 'bg-rose-500/10 text-rose-500 border border-rose-500/20' : 'bg-amber-500/10 text-amber-500 border border-amber-500/20'"
              >
                {{ t('monitor.severeAlert', { level: alert.level }) }}
              </span>
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ alert.ruleName }}</span>
              <span class="text-[11px] font-mono text-[var(--theme-text-muted)]">{{ alert.target }}</span>
            </div>
            <div class="text-xs text-[var(--theme-text-body)]">
              {{ t('monitor.matchedRule') }}<code class="font-mono text-rose-500 bg-[var(--theme-border-subtle)] px-1.5 py-0.5 rounded">{{ alert.matchedCommand }}</code>
            </div>
            <p class="text-[11px] text-[var(--theme-text-muted)]">{{ alert.detail }}</p>
          </div>

          <div class="flex items-center gap-2 flex-shrink-0">
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ alert.timestamp }}</span>
            <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20">
              {{ t('monitor.blocked') }}
            </span>
          </div>
        </div>
      </div>

      <!-- 3. 人工修改与人工审核页面 (挂起任务详情、参数覆盖、终审放行) -->
      <div v-else-if="activeSubTab === 'manual'" class="space-y-6">
        <div
          v-for="run in pendingRuns"
          :key="run.id"
          class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4"
        >
          <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
            <div>
              <div class="flex items-center gap-2">
                <span class="text-xs font-bold text-amber-500">{{ t('monitor.needReview') }}</span>
                <span class="text-sm font-bold text-[var(--theme-text-title)]">{{ run.name }}</span>
                <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-rose-500/10 text-rose-500 border border-rose-500/20">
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

      <!-- 4. 全新同级 Tab: 多 Agent 协同态势大屏与全息日志中心 (Live Matrix & Telemetry Console) -->
      <div v-else-if="activeSubTab === 'agent-screen'" class="space-y-6">
        <!-- TOP MATRIX: 4 阶段多 Agent 协同看板 -->
        <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-5">
          <div class="flex items-center justify-between pb-3 border-b border-[var(--theme-border)]">
            <div class="flex items-center gap-2">
              <span class="w-2.5 h-2.5 rounded-full bg-[var(--status-online)] animate-pulse"></span>
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">多 Agent 协同看板</h2>
            </div>
            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-mono bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]">
              ● SSE 实时同步中
            </span>
          </div>

          <!-- 4 节点卡片流 (Planner -> Auditor -> Specialists -> Inspector) -->
          <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
            <!-- 节点 1: 策划师 -->
            <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary-border)] transition-all flex flex-col justify-between gap-3">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)]"></span>
                  ① 策划师
                </span>
                <span class="text-[10px] px-2 py-0.5 rounded font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
                  就绪
                </span>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="flex justify-between text-[var(--theme-text-muted)]">
                  <span>核心职责</span>
                  <span class="text-[var(--theme-text-title)] font-medium">任务规划与意图解析</span>
                </div>
                <div class="flex justify-between text-[var(--theme-text-muted)] font-mono text-[10px]">
                  <span>模型驱动</span>
                  <span class="text-[var(--theme-text-title)]">{{ settingsStore.llmModel || 'deepseek-chat' }}</span>
                </div>
              </div>
            </div>

            <!-- 节点 2: 审计师 -->
            <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-accent-border)] transition-all flex flex-col justify-between gap-3">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full bg-[var(--theme-accent)]"></span>
                  ② 审计师
                </span>
                <span class="text-[10px] px-2 py-0.5 rounded font-semibold bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)]">
                  安全规则
                </span>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="flex justify-between text-[var(--theme-text-muted)]">
                  <span>审查范围</span>
                  <span class="text-[var(--theme-text-title)] font-medium">命令预检与合规审查</span>
                </div>
                <div class="flex justify-between text-[var(--theme-text-muted)] font-mono text-[10px]">
                  <span>拦截次数</span>
                  <span :class="securityAlerts.length > 0 ? 'text-[var(--theme-danger)] font-bold' : 'text-[var(--theme-text-title)]'">{{ securityAlerts.length }} 次</span>
                </div>
              </div>
            </div>

            <!-- 节点 3: 专科 Agent 委派池 -->
            <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary-border)] transition-all flex flex-col justify-between gap-3">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)]"></span>
                  ③ 专科 Agent
                </span>
                <span class="text-[10px] px-2 py-0.5 rounded font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
                  协同就绪
                </span>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="flex justify-between text-[var(--theme-text-muted)]">
                  <span>执行平台</span>
                  <span class="text-[var(--theme-text-title)] font-medium">网络设备 / 服务器主机</span>
                </div>
                <div class="flex justify-between text-[var(--theme-text-muted)] font-mono text-[10px]">
                  <span>遥测记录</span>
                  <span class="text-[var(--theme-text-title)]">{{ auditStore.logs.length }} 条</span>
                </div>
              </div>
            </div>

            <!-- 节点 4: 检查 Agent -->
            <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--status-online-border)] transition-all flex flex-col justify-between gap-3">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full bg-[var(--status-online)]"></span>
                  ④ 检查 Agent
                </span>
                <span class="text-[10px] px-2 py-0.5 rounded font-semibold bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]">
                  闭环复核
                </span>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="flex justify-between text-[var(--theme-text-muted)]">
                  <span>核验状态</span>
                  <span class="text-[var(--theme-text-title)] font-medium">基线比对与回退准备</span>
                </div>
                <div class="flex justify-between text-[var(--theme-text-muted)] font-mono text-[10px]">
                  <span>流程任务</span>
                  <span class="text-[var(--status-online)] font-bold">{{ workflowStore.runs.length }} 个流程</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- BOTTOM CONSOLE: 各 Agent 全息实时日志中心 -->
        <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-[var(--theme-border)]">
            <div class="flex items-center gap-2">
              <span class="font-mono text-xs px-2 py-0.5 rounded bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold">CONSOLE</span>
              <h3 class="text-sm font-bold text-[var(--theme-text-title)]">各个 Agent 实时交互与执行日志流</h3>
            </div>

            <!-- 控制按钮组 (自动滚屏、清空、复制) -->
            <div class="flex items-center gap-2">
              <label class="flex items-center gap-1.5 text-xs text-[var(--theme-text-muted)] cursor-pointer select-none">
                <input type="checkbox" v-model="autoScrollTelemetry" class="rounded text-[var(--theme-primary)]" />
                <span>自动滚动</span>
              </label>
              <button
                @click="copyAllLogs"
                class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)] transition-colors border border-[var(--theme-border)]"
                title="复制全部日志"
              >
                {{ telemetryCopied ? '已复制' : '复制日志' }}
              </button>
            </div>
          </div>

          <!-- 过滤标签栏 (全部 / 策划师 / 审计师 / 专科Agent / 检查Agent) -->
          <div class="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
            <button
              v-for="role in logRoles"
              :key="role.id"
              @click="activeLogRole = role.id"
              class="px-3 py-1 rounded-lg font-medium transition-all"
              :class="activeLogRole === role.id ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-sm' : 'bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'"
            >
              {{ role.label }}
            </button>
          </div>

          <!-- 终端黑框日志流容器 (Terminal Log Box) -->
          <div
            ref="telemetryConsoleRef"
            class="rounded-xl border border-black/20 bg-[var(--theme-bg-terminal)] p-4 font-mono text-xs overflow-y-auto max-h-[420px] space-y-2 select-text"
          >
            <div v-if="filteredTelemetryLogs.length === 0" class="text-center py-10 text-[var(--theme-text-muted)]">
              暂无匹配的 Agent 日志记录。在交互舱与 AI 对话或触发排查任务时，此处将实时展示各 Agent 详细思考与执行轨迹。
            </div>

            <div
              v-for="(log, idx) in filteredTelemetryLogs"
              :key="idx"
              class="leading-relaxed hover:bg-white/5 p-1 rounded transition-colors flex items-start gap-2.5"
            >
              <span class="text-neutral-500 flex-shrink-0 text-[11px]">{{ log.timestamp }}</span>
              <span
                class="px-1.5 py-0.2 rounded text-[10px] font-bold uppercase flex-shrink-0"
                :class="getRoleBadgeClass(log.role)"
              >
                {{ log.role }}
              </span>
              <span class="text-neutral-300 flex-1 whitespace-pre-wrap break-all">{{ log.message }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from "vue";
import { useWorkflowStore } from "../stores/workflowStore";
import { useAuditStore } from "../stores/auditStore";
import { useChatStore } from "../stores/chatStore";
import { useSettingsStore } from "../stores/settingsStore";
import { useI18n } from "../i18n";
import type { WorkflowRunItem } from "../types/models";

const workflowStore = useWorkflowStore();
const auditStore = useAuditStore();
const chatStore = useChatStore();
const settingsStore = useSettingsStore();
const { t } = useI18n();
const activeSubTab = computed({
  get: () => workflowStore.activeSubTab,
  set: (val: string) => {
    workflowStore.activeSubTab = val;
  },
});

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
    ruleName: (l as any).matched_rule || (l.verdict === "BLOCK" ? "高危指令阻断规则" : "高危变更审批规则"),
    target: l.device_name || "Device",
    matchedCommand: l.command,
    detail: `由操作员 ${l.operator} 下发的高危操作，经安全规则实时判定为 ${l.verdict}。`,
    timestamp: l.timestamp,
  }));
});

const subTabs = computed(() => [
  { id: "workflow", label: t("monitor.tab.workflow"), badge: 0 },
  { id: "alerts", label: t("monitor.tab.alerts"), badge: securityAlerts.value.length },
  { id: "manual", label: t("monitor.tab.manual"), badge: workflowStore.pendingApprovalsCount },
  { id: "agent-screen", label: t("monitor.tab.agentScreen"), badge: 0 },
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

// 4. 多 Agent 实时态势与全息日志中心状态
const activeLogRole = ref("all");
const autoScrollTelemetry = ref(true);
const telemetryCopied = ref(false);
const telemetryConsoleRef = ref<HTMLElement | null>(null);

const logRoles = [
  { id: "all", label: "全部日志" },
  { id: "planner", label: "策划师" },
  { id: "auditor", label: "审计师" },
  { id: "specialist", label: "专科 Agent" },
  { id: "inspector", label: "检查 Agent" },
];

interface TelemetryLogEntry {
  timestamp: string;
  role: string;
  message: string;
  rawRole: string;
}

const telemetryLogs = computed<TelemetryLogEntry[]>(() => {
  const list: TelemetryLogEntry[] = [];

  // 1. 来自审计与规则防线的日志
  auditStore.logs.forEach((l) => {
    list.push({
      timestamp: l.timestamp ? l.timestamp.split(" ")[1] || l.timestamp : "刚刚",
      role: "AUDITOR",
      rawRole: "auditor",
      message: `[安全裁决 ${l.verdict}] 设备: ${l.device_name || 'Device'} | 指令: ${l.command} | 操作员: ${l.operator} (规则: ${(l as any).matched_rule || 'SEC-BASELINE'})`,
    });
  });

  // 2. 来自 Chat 中 Agent 的推理与工具执行步进
  chatStore.messages.forEach((m) => {
    if (m.role === "agent") {
      if (m.content) {
        list.push({
          timestamp: m.timestamp || "刚刚",
          role: "PLANNER",
          rawRole: "planner",
          message: `[意图规划/回复] ${m.content.slice(0, 160)}${m.content.length > 160 ? '...' : ''}`,
        });
      }
      if (m.toolSteps) {
        m.toolSteps.forEach((s) => {
          const isSpecialist = s.name === "delegate_subagent_task";
          list.push({
            timestamp: m.timestamp || "刚刚",
            role: isSpecialist ? "SPECIALIST" : "PLANNER",
            rawRole: isSpecialist ? "specialist" : "planner",
            message: `[工具调用 ${s.name}] 参数: ${JSON.stringify(s.arguments)} | 状态: ${s.status} ${s.duration_ms ? `(${s.duration_ms}ms)` : ''}`,
          });
          if (s.result?.stdout) {
            list.push({
              timestamp: m.timestamp || "刚刚",
              role: "SPECIALIST",
              rawRole: "specialist",
              message: `[终端输出] ${s.result.stdout.trim()}`,
            });
          }
        });
      }
      if (m.subagentLogs) {
        m.subagentLogs.forEach((sub) => {
          list.push({
            timestamp: sub.timestamp || "刚刚",
            role: sub.role.toUpperCase(),
            rawRole: "specialist",
            message: `[${sub.specialist_name}] ${sub.content.trim()}`,
          });
        });
      }
    }
  });

  // 3. 来自 Workflow Saga 步骤执行
  workflowStore.runs.forEach((r) => {
    (r.steps || []).forEach((s: any) => {
      list.push({
        timestamp: r.created_at ? r.created_at.split("T")[1]?.slice(0, 8) || "刚刚" : "刚刚",
        role: "INSPECTOR",
        rawRole: "inspector",
        message: `[Saga 工作流验证] 任务: ${r.name} | 步骤: ${s.name} | 状态: ${s.status} | 耗时: ${s.duration_ms || 12}ms`,
      });
    });
  });

  return list;
});

const filteredTelemetryLogs = computed(() => {
  if (activeLogRole.value === "all") {
    return telemetryLogs.value;
  }
  return telemetryLogs.value.filter((l) => l.rawRole === activeLogRole.value);
});

watch(
  () => telemetryLogs.value.length,
  () => {
    if (autoScrollTelemetry.value) {
      nextTick(() => {
        if (telemetryConsoleRef.value) {
          telemetryConsoleRef.value.scrollTop = telemetryConsoleRef.value.scrollHeight;
        }
      });
    }
  }
);

function getRoleBadgeClass(role: string): string {
  const r = role.toUpperCase();
  if (r.includes("PLANNER")) {
    return "bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]";
  }
  if (r.includes("AUDITOR")) {
    return "bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)]";
  }
  if (r.includes("SPECIALIST") || r.includes("HOST") || r.includes("NET") || r.includes("SERVER")) {
    return "bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]";
  }
  if (r.includes("INSPECTOR") || r.includes("VERIFY")) {
    return "bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]";
  }
  return "bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] border border-[var(--theme-border)]";
}

async function copyAllLogs() {
  const text = filteredTelemetryLogs.value
    .map((l) => `[${l.timestamp}] [${l.role}] ${l.message}`)
    .join("\n");
  try {
    await navigator.clipboard.writeText(text);
    telemetryCopied.value = true;
    setTimeout(() => {
      telemetryCopied.value = false;
    }, 2000);
  } catch (err) {
    console.error("Failed to copy logs:", err);
  }
}
</script>

