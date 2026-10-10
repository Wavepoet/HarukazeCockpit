<template>
  <div class="agent-chat-layout">
    <!-- 会话流展示区 (可滚动，940px 居中流) -->
    <div ref="streamRef" class="chat-stream-container">
      <!-- 空会话就绪态 (Live 模式默认无伪造聊天记录) -->
      <div v-if="chatStore.messages.length === 0" class="h-full flex flex-col items-center justify-center text-center p-8 max-w-lg mx-auto select-none my-auto">
        <div class="w-16 h-16 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] flex items-center justify-center mb-4 shadow-sm hover:scale-105 transition-all">
          <svg viewBox="0 0 102.2 113.6" class="w-9 h-10" aria-label="hzrukaze Logo">
            <g fill="var(--theme-logo-color)">
              <path
                d="M98.5,21.8C98.4,21.7,98.2,21.6,98.1,21.5C97.3,20.9,96.4,20.4,95.5,20.1C93.7,19.4,91.6,19.3,89.7,19.8L27.5,36.1L27.5,83.6L23.2,84.7L23.2,32.2L88.8,16.1L82.6,12.5L18.2,28.3L18.2,86L13.7,87.2L13.7,25.4L77.7,9.7L71.5,6L8.7,21.5L8.7,88C8,87.8,7.4,87.5,6.8,87.1C5.7,86.2,5,84.9,5,83.4L5,19L67.5,3.6L61.3,0L0,15.1L0,83.4C0,86.5,1.4,89.3,3.8,91.1C5.5,92.4,7.6,93.1,9.7,93.1C10.5,93.1,11.4,93,12.2,92.8L74.3,76.5L74.3,29L78.6,27.9L78.6,79.5L11,96.1L16.7,99.9L83.8,83.4L83.8,26.5L88.3,25.3L88.3,86.3L21.2,102.8L26.8,106.6L93.3,90.3L93.3,24.6C94,24.7,94.6,25,95.2,25.5C96.4,26.4,97.1,27.8,97.1,29.3L97.1,93.7L31.6,109.8L37.3,113.6L102.2,97.6L102.2,29.2C101.9,26.4,100.7,23.7,98.5,21.8ZM32.5,82.3L32.5,40L69.3,30.3L69.3,72.6L32.5,82.3Z"
              />
              <path
                transform="matrix(0.5544 0 0 0.5544 -115.11 -118.59)"
                stroke="var(--theme-logo-color)"
                stroke-width="0.149"
                d="M301.69 306.06Q301.69 295.91 301.69 285.75 301.69 285.75 301.69 285.75 313.64 282.64 325.58 279.54 325.58 310.29 325.58 341.04 313.64 344.14 301.69 347.25 301.69 337.1 301.69 326.94 299.39 327.53 297.1 328.13 297.1 338.29 297.1 348.44 285.16 351.54 273.2 354.65 273.2 323.9 273.2 293.15 285.16 290.04 297.1 286.94 297.1 297.1 297.1 307.25 299.39 306.65 301.69 306.06 301.69 306.06 301.69 306.06"
              />
            </g>
          </svg>
        </div>
        <h2 class="text-base font-bold text-[var(--theme-text-title)]">AI 运维交互座舱就绪</h2>
        <p class="text-xs text-[var(--theme-text-muted)] mt-1.5 leading-relaxed">
          {{ settingsStore.agentMode === 'single' ? '当前处于全栈 SRE 单 Agent 模式，端到端统筹网络设备与 Linux 主机运维。' : '当前处于双 Agent 专业协同模式，由网络设备与主机专家按需分工协同排障。' }}
          纯净直连后端网关（FastAPI :8000），已同步受管设备资产并接入实时安全规则预检防线。
        </p>
        <div class="mt-6 flex flex-wrap items-center justify-center gap-2">
          <button
            v-for="tag in quickTags"
            :key="tag"
            @click="applyQuickTag(tag)"
            class="px-3 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] hover:border-[var(--theme-primary)] hover:text-[var(--theme-primary)] transition-all shadow-sm"
          >
            {{ tag }}
          </button>
        </div>
      </div>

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
                  :class="msg.agentType === 'unified' ? 'warm-tag-teal' : (msg.agentType === 'net' ? 'warm-tag-teal' : 'warm-tag-golden')"
                >
                  {{ msg.agentName || (msg.agentType === 'unified' ? '全栈 SRE 智能体' : (msg.agentType === 'net' ? '网络设备 Agent' : '服务器主机 Agent')) }}
                </span>
                <span v-if="msg.targetDevice" class="warm-tag warm-tag-neutral">
                  {{ msg.targetDevice }}
                </span>
              </div>
              <div class="card-timestamp">{{ msg.timestamp }}</div>
            </div>

            <!-- 叙述文本内容 -->
            <div class="agent-narrative" v-html="formatMessageContent(msg.content)"></div>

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
        <div class="flex items-center gap-3">
          <button
            v-if="chatStore.isTyping"
            @click="chatStore.stopStreaming()"
            class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)] hover:bg-[var(--theme-danger)] hover:text-white transition-all flex items-center gap-1.5"
            title="停止当前推理"
          >
            <span class="w-2 h-2 rounded-sm bg-current"></span>
            <span>停止生成</span>
          </button>
          <div class="text-[11px] text-[var(--theme-text-muted)] hidden sm:block">
            按 Enter 发送指令
          </div>
        </div>
      </div>

      <div class="dock-input-row">
        <input
          v-model="inputQuery"
          @keydown.enter="handleSend"
          type="text"
          id="dockInput"
          class="dock-input"
          placeholder="输入自然语言意图或运维指令（例如：检查受管链路状态、下发 BGP 策略、生成回滚脚本）..."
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
import { useDeviceStore } from "../stores/deviceStore";
import { useWorkflowStore } from "../stores/workflowStore";
import { useSettingsStore } from "../stores/settingsStore";

const chatStore = useChatStore();
const deviceStore = useDeviceStore();
const workflowStore = useWorkflowStore();
const settingsStore = useSettingsStore();
const inputQuery = ref("");
const streamRef = ref<HTMLElement | null>(null);

const quickTags = computed(() => {
  const deviceTags = deviceStore.devices.slice(0, 2).map((d) => `@${d.name}`);
  if (settingsStore.agentMode === "single") {
    return [
      ...deviceTags,
      "@全栈SRE",
      "全链路连通性巡检",
      "BGP 路由防漂移",
      "主机端口与安全审计",
    ];
  }
  return [
    ...deviceTags,
    "@网络Agent",
    "BGP 防漂移巡检",
    "@主机Agent",
    "主机防火墙审计",
  ];
});

onMounted(async () => {
  if (deviceStore.devices.length === 0) {
    await deviceStore.fetchDevices();
  }
  if (workflowStore.runs.length === 0) {
    await workflowStore.fetchRuns();
  }
});

function applyQuickTag(tag: string) {
  if (settingsStore.agentMode === "single") {
    inputQuery.value = `对目标 ${tag} 进行全链路连通性与配置基线巡检，输出安全预检方案`;
  } else {
    inputQuery.value = `对目标 ${tag} 执行 BGP 宣告与路由表冗余度巡检，输出沙箱预演草案`;
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (streamRef.value) {
      streamRef.value.scrollTop = streamRef.value.scrollHeight;
    }
  });
}

watch(
  () => {
    const last = chatStore.messages[chatStore.messages.length - 1];
    return last ? last.content.length : 0;
  },
  () => {
    scrollToBottom();
  }
);

function handleSend() {
  const q = inputQuery.value.trim();
  if (!q) return;
  chatStore.sendMessage(q);
  inputQuery.value = "";
  scrollToBottom();
}

function formatMessageContent(raw: string): string {
  if (!raw) return "";
  let text = raw;

  // Code blocks: ```lang\ncode\n```
  text = text.replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (_m, lang, code) => {
    return `<div class="my-2.5 rounded-xl overflow-hidden border border-[var(--theme-border)] bg-[var(--theme-bg-terminal)] text-white text-xs font-mono"><div class="flex items-center justify-between px-3.5 py-1.5 bg-black/40 border-b border-white/10 text-[10px] text-gray-400 font-bold uppercase"><span>${lang || 'CODE'}</span></div><pre class="p-3 text-xs overflow-x-auto text-[var(--theme-text-code)] leading-relaxed m-0">${code.trim()}</pre></div>`;
  });

  // Inline backtick code: `code`
  text = text.replace(/`([^`\n]+)`/g, '<code class="px-1.5 py-0.5 rounded bg-[var(--theme-border-subtle)] font-mono text-[11px] text-[var(--theme-primary)] font-semibold">$1</code>');

  // Bold: **text**
  text = text.replace(/\*\*([^*]+)\*\*/g, '<strong class="font-bold text-[var(--theme-text-title)]">$1</strong>');

  // Convert newlines to <br/>
  text = text.replace(/\n/g, "<br/>");

  return text;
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
