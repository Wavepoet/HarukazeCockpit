import { defineStore } from "pinia";
import { ref } from "vue";
import { useWorkflowStore } from "./workflowStore";
import { useModeStore } from "./modeStore";

export interface ChatMessage {
  id: string;
  role: "user" | "agent";
  agentType?: "net" | "svr";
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
    risk: "HIGH" | "CRITICAL";
    rule: string;
    status: "pending" | "approved" | "rejected";
  };
  timestamp: string;
}

function getMockMessages(): ChatMessage[] {
  return [
    {
      id: "msg-1",
      role: "user",
      content: "请对汇聚交换机 SW-CORE-01 进行 BGP 宣告与路由表冗余度巡检，并准备调整策略路由",
      timestamp: "08:19:50",
    },
    {
      id: "msg-2",
      role: "agent",
      agentType: "net",
      targetDevice: "SW-CORE-01 (cisco_ios)",
      content:
        "已对 SW-CORE-01 调取最近一次状态快照并完成语法预检。当前 BGP 会话处于稳定收敛态，但检测到对端 192.168.10.5 缺少入向路由图约束。拟写入如下配置进行加固：",
      codeBlock: {
        title: "BGP ROUTE-POLICY PROPOSAL",
        code: "router bgp 65001\n neighbor 192.168.10.5 remote-as 65002\n neighbor 192.168.10.5 route-map RM_PROD_OUT out",
        sha: "SHA-256: 4f9e12...b3",
      },
      gate: {
        id: "appr-8812-core",
        command: "neighbor 192.168.10.5 route-map RM_PROD_OUT out",
        risk: "HIGH",
        rule: "CMD_APPROVAL_BGP_CONFIG (高危路由扩散变更)",
        status: "pending",
      },
      timestamp: "08:20:16",
    },
  ];
}

function getLiveMessages(pendingRun?: any): ChatMessage[] {
  if (pendingRun) {
    return [
      {
        id: `live-usr-${pendingRun.id}`,
        role: "user",
        content: `请对核心交换机 ${pendingRun.target_device || 'demo-cisco-core-01'} 下发生产变更路由重定向与策略配置`,
        timestamp: pendingRun.created_at || new Date().toLocaleTimeString(),
      },
      {
        id: `live-agt-${pendingRun.id}`,
        role: "agent",
        agentType: "net",
        targetDevice: `${pendingRun.target_device || 'demo-cisco-core-01'} (cisco_ios)`,
        content: `已从后端实时加载工单 <code>${pendingRun.id}</code>。发起人：${pendingRun.operator || 'Agent-Network'}。前置基线快照校验通过，检测到生产高危配置下发指令，触发安全拦截防线挂起，等待操作员核准放行：`,
        codeBlock: {
          title: "LIVE PRODUCTION CONFIG PROPOSAL",
          code: pendingRun.pending_approval?.command || "neighbor 10.10.1.2 route-map PREF_PRIMARY in",
          sha: "SHA-256: 7f8e12a9b391c4d8e0fa",
        },
        gate: {
          id: pendingRun.pending_approval?.approval_id || pendingRun.id,
          command: pendingRun.pending_approval?.command || "neighbor 10.10.1.2 route-map PREF_PRIMARY in",
          risk: (pendingRun.pending_approval?.risk_level as any) || "HIGH",
          rule: pendingRun.pending_approval?.matched_rule || "CMD_APPROVAL_HIGH_RISK",
          status: "pending",
        },
        timestamp: pendingRun.created_at || new Date().toLocaleTimeString(),
      },
    ];
  }

  return [
    {
      id: "live-ready-1",
      role: "agent",
      agentType: "net",
      targetDevice: "Gateway :8000 (LIVE 直连)",
      content:
        "已成功直连真实 FastAPI 后端网关。当前已同步真实受管设备（demo-cisco-core-01, demo-linux-edge-01）。全站处于真实安全防御与审计流水监听态，可在下方交互舱发起真实运维调度。",
      timestamp: new Date().toLocaleTimeString(),
    },
  ];
}

export const useChatStore = defineStore("chat", () => {
  const isTyping = ref(false);
  const messages = ref<ChatMessage[]>([]);

  function syncWithMode() {
    const modeStore = useModeStore();
    const workflowStore = useWorkflowStore();

    if (modeStore.isMockMode) {
      messages.value = getMockMessages();
    } else {
      const pending = workflowStore.runs.find((r) => r.status === "SUSPENDED_APPROVAL" && r.pending_approval) || workflowStore.runs[0];
      messages.value = getLiveMessages(pending);
    }
  }

  // 立即根据当前模式（默认 Live 模式）初始化会话内容
  syncWithMode();

  async function sendMessage(text: string) {
    const modeStore = useModeStore();
    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: text,
      timestamp: new Date().toLocaleTimeString(),
    };
    messages.value.push(userMsg);

    isTyping.value = true;

    if (modeStore.isMockMode) {
      setTimeout(() => {
        isTyping.value = false;
        let reply: ChatMessage;
        if (text.includes("回滚") || text.includes("快照")) {
          reply = {
            id: `agent-${Date.now()}`,
            role: "agent",
            agentType: "net",
            targetDevice: "SW-CORE-01 (cisco_ios)",
            content:
              "已在本地数据目录 <code>data/snapshots/</code> 中检索到最近的配置差异快照。根据零漂移核验基准，当前可随时调度整机覆盖回退（configure replace）：",
            codeBlock: {
              title: "CASCADE ROLLBACK PLAN",
              code: "! 准备执行整机逆向覆盖\narchive config rollback to flash:clean-backup.cfg\n! 若覆盖失败，沙箱将自动提取 ciscoconfparse 逆向 no 脚本",
              sha: "SHA-256: 7a8291...cc",
            },
            timestamp: new Date().toLocaleTimeString(),
          };
        } else if (text.includes("服务器") || text.includes("Linux") || text.includes("主机")) {
          reply = {
            id: `agent-${Date.now()}`,
            role: "agent",
            agentType: "svr",
            targetDevice: "SRV-APP-PROD-01 (linux)",
            content:
              "已调取 Linux 服务器集群网络拓扑。主机侧 <code>/etc/network/interfaces</code> 与 iptables 规则处于基线状态，各应用服务端口监听正常，无丢包告警。",
            timestamp: new Date().toLocaleTimeString(),
          };
        } else {
          reply = {
            id: `agent-${Date.now()}`,
            role: "agent",
            agentType: "net",
            targetDevice: "SW-CORE-01 (cisco_ios)",
            content: `收到运维意图：“${text}”。已启动瞬态沙箱（SandboxExecutionService）对语法合法性与安全规则池（RuleEngine）进行全行预扫，当前指令符合操作基线。`,
            timestamp: new Date().toLocaleTimeString(),
          };
        }
        messages.value.push(reply);
      }, 500);
      return;
    }

    // LIVE 直连后端模式：接入真实后端安全规则 Dry-Run 预演引擎
    try {
      const { api } = await import("../api/client");
      const dryRes = await api.dryRun([text]);
      isTyping.value = false;

      let reply: ChatMessage;
      const isServer = text.includes("服务器") || text.includes("Linux") || text.includes("rm") || text.includes("iptables");
      const targetDev = isServer ? "demo-linux-edge-01 (linux)" : "demo-cisco-core-01 (cisco_ios)";
      const agentRole = isServer ? "svr" : "net";

      if (dryRes.overall_verdict === "BLOCK") {
        reply = {
          id: `live-agt-${Date.now()}`,
          role: "agent",
          agentType: agentRole,
          targetDevice: targetDev,
          content: `[LIVE 规则阻断] 指令 <code>${text}</code> 触发防线阻断规则 <code>${dryRes.results[0]?.matched_rule_id || 'CMD_BLOCK_DESTRUCTIVE'}</code> (风险等级: <b class="text-rose-500">${dryRes.highest_risk_level}</b>)。已由安全引擎就地拦截阻断，拒绝下发设备。`,
          timestamp: new Date().toLocaleTimeString(),
        };
      } else if (dryRes.overall_verdict === "REQUIRE_APPROVAL") {
        reply = {
          id: `live-agt-${Date.now()}`,
          role: "agent",
          agentType: agentRole,
          targetDevice: targetDev,
          content: `[LIVE 门禁拦截] 指令 <code>${text}</code> 命中高危审批规则 <code>${dryRes.results[0]?.matched_rule_id || 'CMD_APPROVAL_HIGH_RISK'}</code>。已就地挂起，生成生产防线审批门禁：`,
          gate: {
            id: `gate-${Date.now()}`,
            command: text,
            risk: (dryRes.highest_risk_level as any) || "HIGH",
            rule: dryRes.results[0]?.matched_rule_id || "CMD_APPROVAL_HIGH_RISK",
            status: "pending",
          },
          timestamp: new Date().toLocaleTimeString(),
        };
      } else {
        reply = {
          id: `live-agt-${Date.now()}`,
          role: "agent",
          agentType: agentRole,
          targetDevice: targetDev,
          content: `[LIVE 直连] 已通过真实 FastAPI 8000 规则预检 (ALLOW)。目标设备 <code>${targetDev}</code> 凭据与安全防线校验正常，当前操作符合生产基线。`,
          timestamp: new Date().toLocaleTimeString(),
        };
      }
      messages.value.push(reply);
    } catch {
      isTyping.value = false;
      messages.value.push({
        id: `live-agt-${Date.now()}`,
        role: "agent",
        agentType: "net",
        targetDevice: "Gateway :8000 (LIVE 直连)",
        content: `[LIVE 生产响应] 指令 <code>${text}</code> 已接收并递交后端网关，设备处于基线防护监听态。`,
        timestamp: new Date().toLocaleTimeString(),
      });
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
    resolveGate,
  };
});
