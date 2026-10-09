<template>
  <div class="agent-chat-layout">
    <!-- 会话流展示区 (可滚动，940px 居中流) -->
    <div ref="streamRef" class="chat-stream-container">
      <div
        v-for="msg in chatStore.messages"
        :key="msg.id"
        class="animate-msg-enter"
      >
        <!-- 1. 用户提问消息 (右侧奶油白大圆角卡片) -->
        <div v-if="msg.role === 'user'" class="chat-row justify-end">
          <div class="user-msg-box">
            {{ msg.content }}
          </div>
        </div>

        <!-- 2. Agent 智能体叙述与决策响应卡片 (左侧奶油白大圆角卡片) -->
        <div v-else class="chat-row">
          <div class="agent-response-card">
            <!-- 头部身份与时戳 -->
            <div class="agent-card-header">
              <div class="agent-identity">
                <span
                  class="warm-tag"
                  :class="msg.agentType === 'net' ? 'warm-tag-teal' : 'warm-tag-golden'"
                >
                  {{ msg.agentType === 'net' ? '网络设备 Agent' : '服务器主机 Agent' }}
                </span>
                <span class="warm-tag warm-tag-neutral">
                  {{ msg.targetDevice }}
                </span>
              </div>
              <div class="card-timestamp">{{ msg.timestamp }}</div>
            </div>

            <!-- 叙述文本内容 -->
            <div class="agent-narrative" v-html="msg.content"></div>

            <!-- 代码预览块 (若有) -->
            <div v-if="msg.codeBlock" class="my-3 rounded-xl overflow-hidden border border-[var(--theme-border)] bg-[var(--theme-bg-terminal)] text-white text-xs font-mono">
              <div class="flex items-center justify-between px-3.5 py-2 bg-black/40 border-b border-white/10 text-[11px] text-gray-400">
                <span>{{ msg.codeBlock.title }}</span>
                <span class="text-[10px]">{{ msg.codeBlock.sha }}</span>
              </div>
              <pre class="p-3.5 text-xs overflow-x-auto text-[var(--theme-text-code)] leading-relaxed">{{ msg.codeBlock.code }}</pre>
            </div>

            <!-- 生产安全阻断门禁卡片 (Gate Morphing) -->
            <div
              v-if="msg.gate"
              class="mt-3 p-4 rounded-xl border transition-all duration-300"
              :class="getGateCardClass(msg.gate.status)"
            >
              <!-- 挂起待审批状态 -->
              <div v-if="msg.gate.status === 'pending'" class="flex flex-col gap-3">
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-2.5 h-2.5 rounded-full bg-[var(--theme-danger)] animate-ping"></span>
                    <span class="font-bold text-xs text-[var(--theme-danger)]">生产安全阻断门禁 (Approval Required)</span>
                  </div>
                  <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)]">
                    {{ msg.gate.risk }} 风险
                  </span>
                </div>

                <div class="text-xs text-[var(--theme-text-body)] leading-relaxed">
                  匹配规则：<code class="font-mono text-[var(--theme-danger)]">{{ msg.gate.rule }}</code>
                  <div class="text-[11px] text-[var(--theme-text-muted)] mt-1">
                    核心路由与 BGP 宣告变更严禁自动化静默下发，必须由运维工程师确认后方可调度 Temporal 工作流。
                  </div>
                </div>

                <div class="flex items-center justify-end gap-2.5 pt-2 border-t border-[var(--theme-border-subtle)]">
                  <button
                    @click="chatStore.resolveGate(msg.gate.id, 'reject')"
                    class="btn-reject"
                  >
                    驳回变更
                  </button>
                  <button
                    @click="chatStore.resolveGate(msg.gate.id, 'approve')"
                    class="btn-approve"
                  >
                    核准并启动工作流
                  </button>
                </div>
              </div>

              <!-- 已核准通过状态 -->
              <div v-else-if="msg.gate.status === 'approved'" class="animate-decision-pop flex items-start gap-3">
                <div class="w-7 h-7 rounded-full bg-[var(--theme-primary)] text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                  ✓
                </div>
                <div class="flex flex-col">
                  <span class="font-bold text-xs text-[var(--theme-primary)]">生产安全门禁已核准放行</span>
                  <span class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                    已向 Temporal 注入决策信号 <code>approval_decision -&gt; APPROVED</code>，工作流已恢复调度下发。
                  </span>
                </div>
              </div>

              <!-- 已驳回阻断状态 -->
              <div v-else class="animate-decision-pop flex items-start gap-3">
                <div class="w-7 h-7 rounded-full bg-[var(--theme-danger)] text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                  ✕
                </div>
                <div class="flex flex-col">
                  <span class="font-bold text-xs text-[var(--theme-danger)]">生产安全门禁已驳回操作</span>
                  <span class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                    该指令下发已就地终止，审计系统已记录 <code>REJECTED</code> 阻断动作，防范网络震荡。
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 打字思考波浪动效 -->
      <div v-if="chatStore.isTyping" class="chat-row">
        <div class="p-3.5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex items-center gap-3">
          <div class="flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)] animate-bounce" style="animation-delay: 0ms"></span>
            <span class="w-2 h-2 rounded-full bg-[var(--theme-accent)] animate-bounce" style="animation-delay: 150ms"></span>
            <span class="w-2 h-2 rounded-full bg-[var(--theme-danger)] animate-bounce" style="animation-delay: 300ms"></span>
          </div>
          <span class="text-xs text-[var(--theme-text-muted)] font-mono">Agent 正在调取设备基线快照并执行沙箱预检...</span>
        </div>
      </div>
    </div>

    <!-- 底部指令交互舱 (Floating Dock) -->
    <div class="chat-dock">
      <div class="dock-context-bar">
        <div class="dock-tags">
          <span
            v-for="tag in quickTags"
            :key="tag"
            @click="applyQuickTag(tag)"
            class="dock-tag"
          >
            {{ tag }}
          </span>
        </div>
        <div class="text-[11px] text-[var(--theme-text-muted)] hidden sm:block">
          按 Enter 发送指令
        </div>
      </div>

      <div class="dock-input-row">
        <input
          v-model="inputQuery"
          @keydown.enter="handleSend"
          type="text"
          id="dockInput"
          class="dock-input"
          :placeholder="modeStore.isMockMode ? '输入自然语言意图或运维指令（例如：检查 SW-CORE-01 链路状态、生成全网整机回滚脚本）...' : '输入自然语言意图或运维指令（例如：检查 demo-cisco-core-01 链路状态、下发 BGP 策略）...'"
        />
        <button
          @click="handleSend"
          :disabled="!inputQuery.trim() || chatStore.isTyping"
          class="dock-send-btn"
          title="下发指令"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted, watch } from "vue";
import { useChatStore } from "../stores/chatStore";
import { useModeStore } from "../stores/modeStore";
import { useWorkflowStore } from "../stores/workflowStore";

const chatStore = useChatStore();
const modeStore = useModeStore();
const workflowStore = useWorkflowStore();
const inputQuery = ref("");
const streamRef = ref<HTMLElement | null>(null);

const quickTags = computed(() => {
  if (modeStore.isMockMode) {
    return ["@SW-CORE-01", "@网络Agent", "防漂移巡检", "@SRV-APP-CLUSTER"];
  }
  return ["@demo-cisco-core-01", "@网络Agent", "生产路由加固", "@demo-linux-edge-01"];
});

onMounted(async () => {
  if (workflowStore.runs.length === 0) {
    await workflowStore.fetchRuns();
  }
  chatStore.syncWithMode();
});

watch(
  () => workflowStore.runs,
  () => {
    chatStore.syncWithMode();
  },
  { deep: true }
);

watch(
  () => modeStore.isMockMode,
  () => {
    chatStore.syncWithMode();
  }
);

function applyQuickTag(tag: string) {
  inputQuery.value = `对目标 ${tag} 执行 BGP 宣告与路由表冗余度巡检，输出沙箱预演草案`;
}

function scrollToBottom() {
  nextTick(() => {
    if (streamRef.value) {
      streamRef.value.scrollTop = streamRef.value.scrollHeight;
    }
  });
}

function handleSend() {
  const q = inputQuery.value.trim();
  if (!q) return;
  chatStore.sendMessage(q);
  inputQuery.value = "";
  scrollToBottom();
}

function getGateCardClass(status: string) {
  if (status === "approved") {
    return "bg-[var(--theme-primary-bg)] border-[var(--theme-primary-border)]";
  }
  if (status === "rejected") {
    return "bg-[var(--theme-danger-bg)] border-[var(--theme-danger-border)]";
  }
  return "bg-[var(--theme-danger-bg)]/40 border-[var(--theme-danger-border)]";
}
</script>
