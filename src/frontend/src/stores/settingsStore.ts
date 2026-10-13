import { defineStore } from "pinia";
import { ref, watch } from "vue";

export interface SkillItem {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
  category?: "server" | "network" | "custom" | string;
  isCustom?: boolean;
  content?: string;
  fileName?: string;
}

export interface McpServerItem {
  id: string;
  name: string;
  endpoint: string;
  status: "connected" | "disconnected" | "testing";
}

const defaultSkills: SkillItem[] = [
  {
    id: "linux-host-diagnostics",
    name: "Linux 主机与系统底层诊断",
    description: "系统负载、CPU/内存/磁盘瓶颈与系统服务故障排障，执行只读探针诊断并排查系统日志",
    enabled: true,
    category: "server",
  },
  {
    id: "docker-container-ops",
    name: "Docker 容器与虚拟网络治理",
    description: "容器状态排障、日志巡检与桥接虚拟网络排查，涉及容器重建与网络清理必须提交工单审批",
    enabled: true,
    category: "server",
  },
  {
    id: "linux-firewall-audit",
    name: "Linux 主机防火墙与策略审计",
    description: "审计 Linux 宿主机 iptables/nftables/ufw 防火墙规则链、NAT 转换与监听端口一致性，严禁直接清空策略",
    enabled: true,
    category: "server",
  },
  {
    id: "network-troubleshooter",
    name: "网络设备全息故障排查",
    description: "遵循 OSI 模型从物理层到路由层逐步排查交换机与路由器异常，执行状态分析与丢包定性",
    enabled: true,
    category: "network",
  },
  {
    id: "bgp-routing-inspection",
    name: "BGP 路由与对等体防漂移巡检",
    description: "实时巡检 BGP Neighbor 会话状态、翻动次数与路由属性偏差，严禁直接重启 BGP 进程或清空邻居",
    enabled: true,
    category: "network",
  },
  {
    id: "network-interface-telemetry",
    name: "网络设备接口遥测与链路状态分析",
    description: "分析物理端口与聚合链路错包、双工模式及光模块收发光功率衰耗，识别光衰或物理层异常",
    enabled: true,
    category: "network",
  },
  {
    id: "rollback-synthesis",
    name: "Saga 反向回滚指令自动合成",
    description: "基于采集的 Baseline Snapshot 动态合成 configure replace 或配置逆操作",
    enabled: true,
    category: "custom",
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
        const existing = map.get(item.id)!;
        existing.enabled = Boolean(item.enabled);
        if (item.content) existing.content = item.content;
      } else if (item && item.id) {
        map.set(item.id, {
          ...item,
          enabled: Boolean(item.enabled),
          isCustom: item.isCustom ?? true,
        });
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

  function importCustomSkill(skill: {
    id?: string;
    name: string;
    description: string;
    content: string;
    category?: string;
    fileName?: string;
  }): SkillItem {
    const id = skill.id || `custom-${Date.now()}`;
    const existingIndex = skills.value.findIndex((s) => s.id === id || s.name === skill.name);
    const newSkill: SkillItem = {
      id,
      name: skill.name,
      description: skill.description || "自定义导入技能",
      content: skill.content,
      category: skill.category || "custom",
      enabled: true,
      isCustom: true,
      fileName: skill.fileName,
    };
    if (existingIndex >= 0) {
      skills.value[existingIndex] = newSkill;
    } else {
      skills.value.unshift(newSkill);
    }
    return newSkill;
  }

  function removeCustomSkill(id: string) {
    skills.value = skills.value.filter((s) => s.id !== id);
  }

  function getEnabledCustomSkills(): SkillItem[] {
    return skills.value.filter((s) => s.enabled && s.isCustom && s.content);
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
    importCustomSkill,
    removeCustomSkill,
    getEnabledCustomSkills,
    addMcpServer,
    removeMcpServer,
  };
});
