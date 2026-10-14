import { defineStore } from "pinia";
import { ref } from "vue";
import { api, type ChatSessionSummary } from "../api/client";
import { useSettingsStore } from "./settingsStore";
import { useWorkflowStore } from "./workflowStore";

export interface ToolStep {
  name: string;
  arguments: Record<string, any>;
  result?: Record<string, any>;
  tool_call_id?: string;
  status?: "running" | "completed" | "error";
  duration_ms?: number;
}

export interface TicketCard {
  trace_id: string;
  device_id: number;
  device_name?: string;
  title: string;
  commands_count: number;
  status: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "agent";
  agentType?: "net" | "svr" | "unified";
  agentName?: string;
  targetDevice?: string;
  content: string;
  codeBlock?: {
    title: string;
    code: string;
    sha?: string;
  };
  toolSteps?: ToolStep[];
  subagentLogs?: Array<{
    role: string;
    specialist_name: string;
    content: string;
    timestamp: string;
  }>;
  tickets?: TicketCard[];
  gate?: {
    id: string;
    command: string;
    risk: "INFO" | "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
    rule: string;
    verdict?: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
    status: "pending" | "approved" | "rejected";
  };
  timestamp: string;
}

export const useChatStore = defineStore("chat", () => {
  const sessions = ref<ChatSessionSummary[]>([]);
  const activeSessionId = ref<string | null>(null);
  const isLoadingSessions = ref(false);
  const isLoadingMessages = ref(false);
  const isTyping = ref(false);
  const isOrchestrationActive = ref(false);
  const isOrchestrationDrawerOpen = ref(false);
  const messages = ref<ChatMessage[]>([]);
  let currentAbortController: AbortController | null = null;

  function syncWithMode() {
    // 保留 hook 接口
  }

  function stopStreaming() {
    if (currentAbortController) {
      currentAbortController.abort();
      currentAbortController = null;
    }
    isTyping.value = false;
  }

  async function fetchSessions() {
    isLoadingSessions.value = true;
    try {
      const page = await api.getChatSessions(50, 0);
      sessions.value = page.items;
    } catch (err) {
      console.error("Failed to fetch chat sessions:", err);
    } finally {
      isLoadingSessions.value = false;
    }
  }

  async function selectSession(sessionId: string) {
    if (activeSessionId.value === sessionId) return;

    if (isTyping.value) {
      stopStreaming();
    }

    activeSessionId.value = sessionId;
    isLoadingMessages.value = true;
    try {
      const detail = await api.getChatSession(sessionId);
      messages.value = detail.messages.map((m) => {
        const extra = m.extra_metadata || {};
        return {
          id: m.id,
          role: m.role === "assistant" ? "agent" : "user",
          agentType: extra.agentType,
          agentName: extra.agentName,
          targetDevice: extra.targetDevice,
          content: m.content,
          codeBlock: extra.codeBlock,
          toolSteps: extra.toolSteps || extra.tool_steps,
          tickets: extra.tickets,
          gate: extra.gate,
          timestamp: new Date(m.created_at).toLocaleTimeString(),
        };
      });
    } catch (err) {
      console.error(`Failed to load session ${sessionId}:`, err);
    } finally {
      isLoadingMessages.value = false;
    }
  }

  function createNewSession() {
    if (isTyping.value) {
      stopStreaming();
    }
    activeSessionId.value = null;
    messages.value = [];
  }

  async function deleteSession(sessionId: string) {
    try {
      await api.deleteChatSession(sessionId);
      sessions.value = sessions.value.filter((s) => s.id !== sessionId);
      if (activeSessionId.value === sessionId) {
        createNewSession();
      }
    } catch (err) {
      console.error(`Failed to delete session ${sessionId}:`, err);
    }
  }

  async function renameSession(sessionId: string, newTitle: string) {
    if (!newTitle.trim()) return;
    try {
      const updated = await api.updateChatSession(sessionId, { title: newTitle.trim() });
      const item = sessions.value.find((s) => s.id === sessionId);
      if (item) {
        item.title = updated.title;
      }
    } catch (err) {
      console.error(`Failed to rename session ${sessionId}:`, err);
    }
  }

  async function sendMessage(text: string, targetDeviceId?: number | string | null) {
    if (!text.trim()) return;

    if (currentAbortController) {
      currentAbortController.abort();
    }
    currentAbortController = new AbortController();

    const settingsStore = useSettingsStore();

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: text,
      timestamp: new Date().toLocaleTimeString(),
    };
    messages.value.push(userMsg);

    const agentMsg: ChatMessage = {
      id: `agent-${Date.now()}`,
      role: "agent",
      agentType: settingsStore.agentMode === "single" ? "unified" : "net",
      agentName: settingsStore.agentMode === "single" ? "全栈 SRE 智能体" : "AI SRE 智能体",
      targetDevice: "全部受管设备",
      content: "",
      toolSteps: [],
      tickets: [],
      timestamp: new Date().toLocaleTimeString(),
    };
    messages.value.push(agentMsg);
    isTyping.value = true;

    try {
      const historyItems = messages.value
        .slice(0, -2)
        .slice(-10)
        .filter((m) => m.content)
        .map((m) => ({
          role: m.role === "user" ? "user" : "assistant",
          content: m.content,
        }));

      await api.streamAgentChat(
        {
          message: text,
          session_id: activeSessionId.value || undefined,
          agent_mode: settingsStore.agentMode,
          target_device_id: targetDeviceId || null,
          history: historyItems,
          llm_config: {
            endpoint: settingsStore.llmEndpoint,
            api_key: settingsStore.llmApiKey,
            model: settingsStore.llmModel,
          },
          skills: settingsStore.getEnabledSkillIds ? settingsStore.getEnabledSkillIds() : (settingsStore.skills as any[]).filter((s: any) => s.enabled).map((s: any) => s.id),
          custom_skills: settingsStore.getEnabledCustomSkills
            ? settingsStore.getEnabledCustomSkills().map((s: any) => ({
                id: s.id,
                name: s.name,
                description: s.description,
                content: s.content || "",
              }))
            : [],
        },
        {
          onMeta: (meta) => {
            if (meta.session_id) {
              activeSessionId.value = meta.session_id;
            }
            agentMsg.agentType = meta.agent_role as any;
            agentMsg.agentName = meta.agent_name;
            if (meta.target_device) {
              agentMsg.targetDevice = meta.target_device;
            }
          },
          onDelta: (chunk) => {
            agentMsg.content += chunk;
          },
          onToolStart: (toolStart) => {
            if (!agentMsg.toolSteps) {
              agentMsg.toolSteps = [];
            }
            if (toolStart.tool_name === "delegate_subagent_task") {
              isOrchestrationActive.value = true;
            }
            const existing = agentMsg.toolSteps.find((s) => s.tool_call_id === toolStart.tool_call_id);
            if (!existing) {
              agentMsg.toolSteps.push({
                name: toolStart.tool_name,
                arguments: toolStart.arguments,
                tool_call_id: toolStart.tool_call_id,
                status: "running",
              });
            }
          },
          onToolCall: (toolCall) => {
            if (!agentMsg.toolSteps) {
              agentMsg.toolSteps = [];
            }
            if (toolCall.tool_name === "delegate_subagent_task") {
              isOrchestrationActive.value = true;
            }
            const existing = agentMsg.toolSteps.find((s) => s.tool_call_id === toolCall.tool_call_id);
            if (!existing) {
              agentMsg.toolSteps.push({
                name: toolCall.tool_name,
                arguments: toolCall.arguments,
                tool_call_id: toolCall.tool_call_id,
                status: "running",
              });
            }
          },
          onSubagentDelta: (subagentData) => {
            isOrchestrationActive.value = true;
            if (!agentMsg.subagentLogs) {
              agentMsg.subagentLogs = [];
            }
            const lastLog = agentMsg.subagentLogs[agentMsg.subagentLogs.length - 1];
            if (lastLog && lastLog.role === subagentData.role) {
              lastLog.content += subagentData.delta;
            } else {
              agentMsg.subagentLogs.push({
                role: subagentData.role,
                specialist_name: subagentData.specialist_name,
                content: subagentData.delta,
                timestamp: new Date().toLocaleTimeString(),
              });
            }
          },
          onToolResult: (toolResult) => {
            if (!agentMsg.toolSteps) {
              agentMsg.toolSteps = [];
            }
            const step =
              agentMsg.toolSteps.find((s) => s.tool_call_id === toolResult.tool_call_id) ||
              agentMsg.toolSteps.find((s) => s.name === toolResult.tool_name && s.status === "running");
            if (step) {
              step.result = toolResult.result;
              step.status = toolResult.result?.error ? "error" : "completed";
              if (toolResult.duration_ms) {
                step.duration_ms = toolResult.duration_ms;
              }
            } else {
              agentMsg.toolSteps.push({
                name: toolResult.tool_name,
                arguments: {},
                result: toolResult.result,
                tool_call_id: toolResult.tool_call_id,
                status: toolResult.result?.error ? "error" : "completed",
                duration_ms: toolResult.duration_ms,
              });
            }
          },
          onTicket: (ticketData) => {
            if (!agentMsg.tickets) {
              agentMsg.tickets = [];
            }
            if (!agentMsg.tickets.some((t) => t.trace_id === ticketData.trace_id)) {
              agentMsg.tickets.push({
                trace_id: ticketData.trace_id,
                device_id: ticketData.device_id,
                device_name: ticketData.device_name,
                title: ticketData.title,
                commands_count: ticketData.commands_count,
                status: ticketData.status,
              });
            }
          },
          onGate: (gateData) => {
            agentMsg.gate = {
              id: gateData.gate_id,
              command: gateData.command,
              risk: gateData.risk_level as any,
              rule: gateData.matched_rule,
              verdict: gateData.verdict,
              status: gateData.verdict === "BLOCK" ? "rejected" : "pending",
            };
          },
          onDone: (doneData) => {
            isTyping.value = false;
            if (doneData.finish_reason === "error" && !agentMsg.content) {
              agentMsg.content = doneData.error_message || "调用大模型 API 发生异常。";
            }
            // 刷新会话列表展示最新的会话标题和消息计数
            fetchSessions();
          },
          onError: (err) => {
            isTyping.value = false;
            if (!agentMsg.content) {
              agentMsg.content = `❌ 连接后端 Agent 网关失败: ${err.message}`;
            }
          },
        },
        currentAbortController.signal,
      );
    } catch (err: any) {
      if (err.name !== "AbortError") {
        if (!agentMsg.content) {
          agentMsg.content = `❌ 无法与 AI 智能体通信: ${err.message}`;
        }
      }
    } finally {
      isTyping.value = false;
      currentAbortController = null;
    }
  }

  async function resolveGate(gateId: string, action: "approve" | "reject") {
    const msg = messages.value.find((m) => m.gate && m.gate.id === gateId);
    if (!msg || !msg.gate) return;

    msg.gate.status = action === "approve" ? "approved" : "rejected";

    // 联动 workflowStore
    const workflowStore = useWorkflowStore();
    if (action === "approve") {
      await workflowStore.approveGate(gateId);
    } else {
      await workflowStore.rejectGate(gateId);
    }
  }

  async function resolveTicket(traceId: string, action: "approve" | "reject") {
    for (const msg of messages.value) {
      if (msg.tickets) {
        const ticket = msg.tickets.find((t) => t.trace_id === traceId);
        if (ticket) {
          ticket.status = action === "approve" ? "APPROVED" : "REJECTED";
        }
      }
    }

    const workflowStore = useWorkflowStore();
    if (action === "approve") {
      await workflowStore.approveGate(traceId);
    } else {
      await workflowStore.rejectGate(traceId);
    }
  }

  return {
    sessions,
    activeSessionId,
    isLoadingSessions,
    isLoadingMessages,
    messages,
    isTyping,
    isOrchestrationActive,
    isOrchestrationDrawerOpen,
    syncWithMode,
    fetchSessions,
    selectSession,
    createNewSession,
    deleteSession,
    renameSession,
    sendMessage,
    stopStreaming,
    resolveGate,
    resolveTicket,
  };
});
