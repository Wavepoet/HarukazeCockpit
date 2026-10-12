import { defineStore } from "pinia";
import { ref, watch } from "vue";

export interface SkillItem {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
}

export interface McpServerItem {
  id: string;
  name: string;
  endpoint: string;
  status: "connected" | "disconnected" | "testing";
}

const defaultSkills: SkillItem[] = [
  {
    id: "bgp-inspection",
    name: "BGP 路由与对等体防漂移巡检",
    description: "自动对比 BGP Neighbor 状态，识别路由震荡与 Local-Preference 偏差",
    enabled: true,
  },
  {
    id: "docker-sandbox-exec",
    name: "容器沙箱隔离预演与验证",
    description: "在轻量级 Docker 隔离沙箱中预检高危脚本与语法有效性",
    enabled: true,
  },
  {
    id: "rollback-synthesis",
    name: "Saga 反向回滚指令自动合成",
    description: "基于采集的 Baseline Snapshot 动态合成 configure replace 或配置逆操作",
    enabled: true,
  },
  {
    id: "linux-firewall-audit",
    name: "Linux 主机 iptables/nftables 策略审计",
    description: "排查主机端口监听与开放策略的一致性",
    enabled: false,
  },
];

function loadStoredSkills(): SkillItem[] {
  try {
    const raw = localStorage.getItem("hz_skills");
    if (!raw) return defaultSkills;
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return defaultSkills;
    const map = new Map<string, SkillItem>();
    for (const item of defaultSkills) map.set(item.id, { ...item });
    for (const item of parsed) {
      if (item && item.id && map.has(item.id)) {
        map.get(item.id)!.enabled = Boolean(item.enabled);
      } else if (item && item.id) {
        map.set(item.id, item);
      }
    }
    return Array.from(map.values());
  } catch {
    return defaultSkills;
  }
}

function loadStoredMcpServers(): McpServerItem[] {
  try {
    const raw = localStorage.getItem("hz_mcp_servers");
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export const useSettingsStore = defineStore("settings", () => {
  // 1. AI 设置
  const llmEndpoint = ref(localStorage.getItem("hz_llm_endpoint") || "https://api.deepseek.com/v1");
  const llmApiKey = ref(localStorage.getItem("hz_llm_key") || "");
  const llmModel = ref(localStorage.getItem("hz_llm_model") || "deepseek-reasoner");

  const skills = ref<SkillItem[]>(loadStoredSkills());
  const mcpServers = ref<McpServerItem[]>(loadStoredMcpServers());

  // 2. Agent 策略设置
  const agentMode = ref<"single" | "dual">(
    (localStorage.getItem("hz_agent_mode") as any) || "single"
  );
  const collaborationMode = ref<"autonomous" | "interactive">(
    (localStorage.getItem("hz_collab_mode") as any) || "autonomous"
  );
  const reflectionDepth = ref<"standard" | "deep" | "fast">(
    (localStorage.getItem("hz_reflection_depth") as any) || "deep"
  );
  const approvalThreshold = ref<"P0_P1" | "ALL" | "NONE">(
    (localStorage.getItem("hz_approval_threshold") as any) || "P0_P1"
  );

  // 3. 其他系统配置
  const language = ref(localStorage.getItem("hz_language") || "zh-CN");
  const probeIntervalSeconds = ref(Number(localStorage.getItem("hz_probe_interval") || 30));
  const logRetentionDays = ref(Number(localStorage.getItem("hz_log_retention") || 30));

  // 持久化监听
  watch([llmEndpoint, llmApiKey, llmModel], () => {
    localStorage.setItem("hz_llm_endpoint", llmEndpoint.value);
    localStorage.setItem("hz_llm_key", llmApiKey.value);
    localStorage.setItem("hz_llm_model", llmModel.value);
  });

  watch(
    skills,
    (val) => {
      localStorage.setItem("hz_skills", JSON.stringify(val));
    },
    { deep: true }
  );

  watch(
    mcpServers,
    (val) => {
      localStorage.setItem("hz_mcp_servers", JSON.stringify(val));
    },
    { deep: true }
  );

  watch([agentMode, collaborationMode, reflectionDepth, approvalThreshold], () => {
    localStorage.setItem("hz_agent_mode", agentMode.value);
    localStorage.setItem("hz_collab_mode", collaborationMode.value);
    localStorage.setItem("hz_reflection_depth", reflectionDepth.value);
    localStorage.setItem("hz_approval_threshold", approvalThreshold.value);
  });

  watch([language, probeIntervalSeconds, logRetentionDays], () => {
    localStorage.setItem("hz_language", language.value);
    localStorage.setItem("hz_probe_interval", String(probeIntervalSeconds.value));
    localStorage.setItem("hz_log_retention", String(logRetentionDays.value));
  });

  function toggleSkill(id: string) {
    const s = skills.value.find((item) => item.id === id);
    if (s) s.enabled = !s.enabled;
  }

  function setAllSkills(enabled: boolean) {
    for (const s of skills.value) {
      s.enabled = enabled;
    }
  }

  function getEnabledSkillIds(): string[] {
    return skills.value.filter((s) => s.enabled).map((s) => s.id);
  }

  function addMcpServer(name: string, endpoint: string) {
    mcpServers.value.push({
      id: `mcp-${Date.now()}`,
      name: name.trim(),
      endpoint: endpoint.trim(),
      status: "connected",
    });
  }

  function removeMcpServer(id: string) {
    mcpServers.value = mcpServers.value.filter((s) => s.id !== id);
  }

  return {
    llmEndpoint,
    llmApiKey,
    llmModel,
    skills,
    mcpServers,
    agentMode,
    collaborationMode,
    reflectionDepth,
    approvalThreshold,
    language,
    probeIntervalSeconds,
    logRetentionDays,
    toggleSkill,
    setAllSkills,
    getEnabledSkillIds,
    addMcpServer,
    removeMcpServer,
  };
});
