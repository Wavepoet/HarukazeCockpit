export interface DeviceItem {
  id: string;
  name: string;
  device_type: "cisco_ios" | "huawei_vrp" | "arista_eos" | "linux";
  host: string;
  port: number;
  status: "online" | "offline" | "warning";
  cpu_percent: number;
  memory_percent: number;
  bgp_state: string;
  last_snapshot_at: string;
  snapshot_hash: string;
  description: string;
}

export interface SecurityRuleItem {
  id: string;
  rule_id: string;
  rule_type: "command" | "code";
  device_type: string;
  pattern: string;
  action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  description: string;
  enabled: boolean;
}

export interface WorkflowStep {
  name: string;
  status: "pending" | "running" | "completed" | "failed" | "suspended";
  detail: string;
  duration_ms?: number;
}

export interface WorkflowRunItem {
  id: string;
  trace_id: string;
  name: string;
  target_device: string;
  operator: string;
  created_at: string;
  status: "RUNNING" | "SUSPENDED_APPROVAL" | "COMPLETED" | "FAILED" | "REVERTED";
  steps: WorkflowStep[];
  pending_approval?: {
    approval_id: string;
    command: string;
    risk_level: "HIGH" | "CRITICAL";
    matched_rule: string;
    reason: string;
    requested_at: string;
  };
}

export interface AuditRecordItem {
  id: string;
  timestamp: string;
  operator: string;
  device_name: string;
  command: string;
  verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: string;
  duration_ms: number;
  recording_id?: string;
  sha256?: string;
}

export const MOCK_DEVICES: DeviceItem[] = [
  {
    id: "dev-sw-core-01",
    name: "SW-CORE-01",
    device_type: "cisco_ios",
    host: "192.168.10.1",
    port: 22,
    status: "online",
    cpu_percent: 28,
    memory_percent: 42,
    bgp_state: "Established (2 peers)",
    last_snapshot_at: "2026-10-08 08:12:30",
    snapshot_hash: "4f9e12a89c31405e...b391",
    description: "数据中心核心汇聚交换机 (Cisco Catalyst 9500)",
  },
  {
    id: "dev-sw-agg-02",
    name: "SW-AGG-02",
    device_type: "huawei_vrp",
    host: "192.168.10.2",
    port: 22,
    status: "online",
    cpu_percent: 34,
    memory_percent: 56,
    bgp_state: "Established (4 peers)",
    last_snapshot_at: "2026-10-08 07:45:12",
    snapshot_hash: "88c2f10bea93411a...174c",
    description: "骨干接入汇聚交换机 (Huawei CloudEngine 6800)",
  },
  {
    id: "dev-srv-app-01",
    name: "SRV-APP-PROD-01",
    device_type: "linux",
    host: "10.0.100.12",
    port: 22,
    status: "online",
    cpu_percent: 14,
    memory_percent: 68,
    bgp_state: "N/A (OSPF Host)",
    last_snapshot_at: "2026-10-07 23:30:00",
    snapshot_hash: "91e0a4f526b9cc82...3892",
    description: "微服务核心计算节点 (Ubuntu 22.04 LTS)",
  },
  {
    id: "dev-rt-border-01",
    name: "RT-BORDER-01",
    device_type: "arista_eos",
    host: "192.168.1.1",
    port: 22,
    status: "warning",
    cpu_percent: 82,
    memory_percent: 71,
    bgp_state: "Active (Route Flapping)",
    last_snapshot_at: "2026-10-06 18:00:20",
    snapshot_hash: "31d4592a0c4189e3...5118",
    description: "外联出口边界路由器 (Arista 7280R3)",
  },
];

export const MOCK_RULES: SecurityRuleItem[] = [
  {
    id: "rule-01",
    rule_id: "CMD_BLOCK_DESTRUCTIVE_RM",
    rule_type: "command",
    device_type: "linux",
    pattern: "^\\s*(sudo\\s+)?rm\\s+(-[rfRF]{1,4}\\s+|--recursive\\s+).*[/~]",
    action: "BLOCK",
    risk_level: "CRITICAL",
    description: "严禁在根目录或家目录执行全盘递归删除",
    enabled: true,
  },
  {
    id: "rule-02",
    rule_id: "CMD_BLOCK_CISCO_WRITE_ERASE",
    rule_type: "command",
    device_type: "cisco_ios",
    pattern: "^\\s*(write\\s+erase|erase\\s+startup-config)",
    action: "BLOCK",
    risk_level: "CRITICAL",
    description: "严禁在网络交换机抹除启动配置文件",
    enabled: true,
  },
  {
    id: "rule-03",
    rule_id: "CMD_APPROVAL_BGP_CONFIG",
    rule_type: "command",
    device_type: "cisco_ios",
    pattern: "^\\s*(router\\s+bgp|neighbor\\s+.*\\s+route-map)",
    action: "REQUIRE_APPROVAL",
    risk_level: "HIGH",
    description: "对核心网络 BGP 邻居宣告及策略路由变更强制挂起人工门禁审批",
    enabled: true,
  },
  {
    id: "rule-04",
    rule_id: "CMD_APPROVAL_IPTABLES_FLUSH",
    rule_type: "command",
    device_type: "linux",
    pattern: "^\\s*(sudo\\s+)?iptables\\s+-F",
    action: "REQUIRE_APPROVAL",
    risk_level: "HIGH",
    description: "清空生产防火墙规则需经安全主管会签批准",
    enabled: true,
  },
  {
    id: "rule-05",
    rule_id: "CMD_ALLOW_SHOW_COMMANDS",
    rule_type: "command",
    device_type: "all",
    pattern: "^\\s*(show|display|cat|uptime|ip\\s+addr|df\\s+-h)",
    action: "ALLOW",
    risk_level: "LOW",
    description: "只读状态巡检与探针指令常规放行",
    enabled: true,
  },
  {
    id: "rule-06",
    rule_id: "CODE_BLOCK_EXEC_OVER_NETWORK",
    rule_type: "code",
    device_type: "linux",
    pattern: "(curl|wget).*\\|.*(bash|sh|python)",
    action: "BLOCK",
    risk_level: "CRITICAL",
    description: "禁止从公网拉取未校验脚本后直接通过管道管道执行",
    enabled: true,
  },
];

export const MOCK_WORKFLOWS: WorkflowRunItem[] = [
  {
    id: "run-20261008-01",
    trace_id: "trace-9912-bgp-sync",
    name: "SW-CORE-01 BGP 冗余路由策略调整与收敛巡检",
    target_device: "SW-CORE-01",
    operator: "sre-lead@cluster",
    created_at: "2026-10-08 08:20:15",
    status: "SUSPENDED_APPROVAL",
    steps: [
      { name: "环境前置快照采集", status: "completed", detail: "已完成 (SHA-256: 4f9e12...b3)", duration_ms: 120 },
      { name: "安全规则引擎离线预演", status: "completed", detail: "Dry-Run 命中待审批规则 CMD_APPROVAL_BGP_CONFIG", duration_ms: 18 },
      { name: "生产安全门禁审批挂起", status: "suspended", detail: "等待操作员签批放行..." },
      { name: "设备适配层配置下发", status: "pending", detail: "等待审批通过后执行" },
      { name: "环境后置核验与逆向补偿", status: "pending", detail: "等待配置执行后启动" },
    ],
    pending_approval: {
      approval_id: "appr-8812-core",
      command: "router bgp 65001\n neighbor 192.168.10.5 remote-as 65002\n neighbor 192.168.10.5 route-map RM_PROD_OUT out",
      risk_level: "HIGH",
      matched_rule: "CMD_APPROVAL_BGP_CONFIG (高危路由扩散变更)",
      reason: "BGP 路由扩散可能引起生产核心流量路径漂移，需双人复核放行",
      requested_at: "08:20:16",
    },
  },
  {
    id: "run-20261007-02",
    trace_id: "trace-8821-srv-patch",
    name: "SRV-APP-PROD-01 内核安全补丁离线巡检",
    target_device: "SRV-APP-PROD-01",
    operator: "ops-duty@cluster",
    created_at: "2026-10-07 21:04:00",
    status: "COMPLETED",
    steps: [
      { name: "环境前置快照采集", status: "completed", detail: "SHA: 91e0a4f5...", duration_ms: 95 },
      { name: "安全规则引擎离线预演", status: "completed", detail: "无阻断规则", duration_ms: 8 },
      { name: "自动免审批放行", status: "completed", detail: "规则评估通过", duration_ms: 2 },
      { name: "适配层执行", status: "completed", detail: "命令下发完毕", duration_ms: 450 },
      { name: "后置防漂移校验", status: "completed", detail: "环境哈希匹配一致", duration_ms: 88 },
    ],
  },
];

export const MOCK_AUDIT_LOGS: AuditRecordItem[] = [
  {
    id: "audit-101",
    timestamp: "2026-10-08 08:20:16",
    operator: "sre-lead@cluster",
    device_name: "SW-CORE-01",
    command: "router bgp 65001",
    verdict: "REQUIRE_APPROVAL",
    risk_level: "HIGH",
    duration_ms: 12,
    sha256: "9f8a12e3...b71",
  },
  {
    id: "audit-100",
    timestamp: "2026-10-08 08:18:40",
    operator: "ops-guest@terminal",
    device_name: "SRV-APP-PROD-01",
    command: "rm -rf /var/log/*",
    verdict: "BLOCK",
    risk_level: "CRITICAL",
    duration_ms: 4,
    recording_id: "cast-20261008-0818",
    sha256: "e7c2901a...94f",
  },
  {
    id: "audit-099",
    timestamp: "2026-10-08 08:15:22",
    operator: "sre-lead@cluster",
    device_name: "SW-CORE-01",
    command: "show ip bgp summary",
    verdict: "ALLOW",
    risk_level: "LOW",
    duration_ms: 8,
    recording_id: "cast-20261008-0815",
    sha256: "12d8a41c...88e",
  },
  {
    id: "audit-098",
    timestamp: "2026-10-08 08:10:05",
    operator: "auto-inspector@agent",
    device_name: "SW-AGG-02",
    command: "display current-configuration | include bgp",
    verdict: "ALLOW",
    risk_level: "LOW",
    duration_ms: 15,
    sha256: "ab49e102...31f",
  },
  {
    id: "audit-097",
    timestamp: "2026-10-07 23:30:10",
    operator: "sre-lead@cluster",
    device_name: "RT-BORDER-01",
    command: "show interfaces status",
    verdict: "ALLOW",
    risk_level: "LOW",
    duration_ms: 11,
    sha256: "55c91f0a...19d",
  },
];
