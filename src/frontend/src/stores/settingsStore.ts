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
    content: `# Linux 主机与系统底层诊断技能规范
- 针对主机系统瓶颈与故障排障，优先使用只读探针指令确认系统负载、进程与资源状态：
  \`top -b -n 1\`, \`uptime\`, \`free -m\`, \`df -h\`, \`vmstat 1 3\`, \`iostat -xz 1 2\`
- 检查关键系统日志：
  \`journalctl -xe -n 50\`, \`dmesg -T | tail -n 50\`, \`systemctl --failed\`
- 严格禁止使用具有破坏性的排查命令；排障定性后如需重启服务或调优配置，必须通过 create_change_ticket 提交工单。`,
  },
  {
    id: "docker-container-ops",
    name: "Docker 容器与虚拟网络治理",
    description: "容器状态排障、日志巡检与桥接虚拟网络排查，涉及容器重建与网络清理必须提交工单审批",
    enabled: true,
    category: "server",
    content: `# Docker 容器与虚拟网络治理技能规范
- 针对容器异常排查，优先调用 execute_diagnostic_cmd 执行只读诊断：
  \`docker ps -a\`, \`docker logs --tail 100 <container>\`, \`docker inspect <container>\`, \`docker stats --no-stream\`
- 针对容器网络排查：
  \`docker network ls\`, \`docker network inspect <network>\`
- 严禁未经授权直接在生产环境执行 \`docker rm\`, \`docker rmi\`, \`docker network rm\`, \`docker system prune\`；涉及容器重建或网络清理必须通过 create_change_ticket 提交审批工单。`,
  },
  {
    id: "linux-firewall-audit",
    name: "Linux 主机防火墙与策略审计",
    description: "审计 Linux 宿主机 iptables/nftables/ufw 防火墙规则链、NAT 转换与监听端口一致性，严禁直接清空策略",
    enabled: true,
    category: "server",
    content: `# Linux 主机防火墙与策略审计技能规范
- 针对主机网络连通性排障，必须先调用 execute_diagnostic_cmd 获取主机防火墙规则、NAT 表与实际监听端口：
  \`ss -tulpn\`, \`iptables -L -n -v\`, \`nft list ruleset\`, \`ufw status\`，防止安全策略误拦截。
- 严禁执行 \`iptables -F\` 等清空防火墙操作，变更防火墙规则必须生成工单。`,
  },
  {
    id: "network-troubleshooter",
    name: "网络设备故障排查",
    description: "遵循 OSI 模型从物理层到路由层逐步排查交换机与路由器异常，执行状态分析与丢包定性",
    enabled: true,
    category: "network",
    content: `# 网络设备全息故障排查技能规范
- 针对交换机与路由器网络连通性异常，遵循从物理层、链路层到网络层逐步定位原则。
- 优先执行只读状态遥测：
  \`show interfaces status\`, \`show ip interface brief\`, \`show arp\`, \`ping\`, \`traceroute\`, \`show mac address-table\`
- 严禁未经审批关闭物理接口或擦除配置。`,
  },
  {
    id: "bgp-routing-inspection",
    name: "BGP 路由与对等体防漂移巡检",
    description: "实时巡检 BGP Neighbor 会话状态、翻动次数与路由属性偏差，严禁直接重启 BGP 进程或清空邻居",
    enabled: true,
    category: "network",
    content: `# BGP 路由与对等体防漂移巡检技能规范
- 针对网络设备 BGP 排障，必须严格比对 BGP Neighbor 状态、Established 翻动次数、Prefix 接收量与 Local-Preference/MED 属性偏差。
- 优先调用 execute_diagnostic_cmd 执行诊断命令：
  \`show ip bgp summary\`, \`show ip bgp neighbors\`, \`show ip route bgp\`, \`show ip bgp\`
- 严禁重置核心 BGP 进程或清空邻居，相关配置调整必须通过工单发起。`,
  },
  {
    id: "network-interface-telemetry",
    name: "网络设备接口遥测与链路状态分析",
    description: "分析物理端口与聚合链路错包、双工模式及光模块收发光功率衰耗，识别光衰或物理层异常",
    enabled: true,
    category: "network",
    content: `# 网络设备接口遥测与链路状态分析技能规范
- 实时采集网络端口速率、双工模式、CRC 错包（CRC / Input errors / Output drops）、光衰收发光功率（\`show interfaces transceiver\`）。
- 发现错包与丢包激增时，先定位是光模块物理衰耗还是双工不匹配，严禁直接执行 shutdown 端口。`,
  },
  {
    id: "rollback-synthesis",
    name: "Saga 反向回滚指令自动合成",
    description: "基于采集的 Baseline Snapshot 动态合成 configure replace 或配置逆操作",
    enabled: true,
    category: "custom",
    content: `# Saga 反向回滚指令自动合成技能规范
- 凡是调用 \`create_change_ticket\` 生成变更工单时，必须在 \`rollback_commands\` 参数中附带严格对应的【反向回滚指令】（如网络配置撤销或 Linux 逆操作命令）。
- 严禁遗漏反向补偿步骤。`,
  },
];

function loadStoredSkills(): SkillItem[] {
  try {
    const raw = localStorage.getItem("hz_skills");
    if (!raw) return defaultSkills.map((s) => ({ ...s }));
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return defaultSkills.map((s) => ({ ...s }));
    const map = new Map<string, SkillItem>();
    for (const item of defaultSkills) map.set(item.id, { ...item });
    for (const item of parsed) {
      if (item && item.id && map.has(item.id)) {
        const existing = map.get(item.id)!;
        existing.enabled = Boolean(item.enabled);
        if (item.name) existing.name = item.name;
        if (item.description) existing.description = item.description;
        if (item.content !== undefined) existing.content = item.content;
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
    return defaultSkills.map((s) => ({ ...s }));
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

  function updateSkill(id: string, updates: Partial<SkillItem>) {
    const target = skills.value.find((s) => s.id === id);
    if (target) {
      Object.assign(target, updates);
      localStorage.setItem("hz_skills", JSON.stringify(skills.value));
    }
  }

  function deleteSkill(id: string) {
    skills.value = skills.value.filter((s) => s.id !== id);
    localStorage.setItem("hz_skills", JSON.stringify(skills.value));
  }

  function resetSkillsToDefault() {
    skills.value = defaultSkills.map((s) => ({ ...s }));
    localStorage.setItem("hz_skills", JSON.stringify(skills.value));
  }

  function removeCustomSkill(id: string) {
    skills.value = skills.value.filter((s) => s.id !== id);
    localStorage.setItem("hz_skills", JSON.stringify(skills.value));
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
    localStorage.setItem("hz_mcp_servers", JSON.stringify(mcpServers.value));
  }

  function removeMcpServer(id: string) {
    mcpServers.value = mcpServers.value.filter((s) => s.id !== id);
    localStorage.setItem("hz_mcp_servers", JSON.stringify(mcpServers.value));
  }

  function updateMcpServer(id: string, updates: Partial<McpServerItem>) {
    const target = mcpServers.value.find((m) => m.id === id);
    if (target) {
      Object.assign(target, updates);
      localStorage.setItem("hz_mcp_servers", JSON.stringify(mcpServers.value));
    }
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
    updateSkill,
    deleteSkill,
    resetSkillsToDefault,
    getEnabledCustomSkills,
    addMcpServer,
    removeMcpServer,
    updateMcpServer,
  };
});
