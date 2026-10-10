import { defineStore } from "pinia";
import { ref } from "vue";
import { api } from "../api/client";
import { useSettingsStore } from "./settingsStore";
import { useWorkflowStore } from "./workflowStore";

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
  const isTyping = ref(false);
  const messages = ref<ChatMessage[]>([]);
  let currentAbortController: AbortController | null = null;

  function syncWithMode() {
    // 保持真实干净状态，不预置任何假数据
  }

  function stopStreaming() {
    if (currentAbortController) {
      currentAbortController.abort();
      currentAbortController = null;
    }
    isTyping.value = false;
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
          agent_mode: settingsStore.agentMode,
          target_device_id: targetDeviceId || null,
          history: historyItems,
          llm_config: {
            endpoint: settingsStore.llmEndpoint,
            api_key: settingsStore.llmApiKey,
            model: settingsStore.llmModel,
          },
        },
        {
          onMeta: (meta) => {
            agentMsg.agentType = meta.agent_role as any;
            agentMsg.agentName = meta.agent_name;
            if (meta.target_device) {
              agentMsg.targetDevice = meta.target_device;
            }
          },
          onDelta: (chunk) => {
            agentMsg.content += chunk;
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
    const run = workflowStore.runs.find(
      (r) => r.id === gateId || r.pending_approval?.approval_id === gateId
    );
    if (run) {
      if (action === "approve") {
        await workflowStore.approveGate(run.id);
      } else {
        await workflowStore.rejectGate(run.id);
      }
    }
  }

  return {
    messages,
    isTyping,
    syncWithMode,
    sendMessage,
    stopStreaming,
    resolveGate,
  };
});
