export type ConnectionProtocol =
  | "ssh"
  | "netconf"
  | "restconf"
  | "vendor_api"
  | "telnet"
  | "snmp";

export interface ProtocolOptions {
  tls_verify?: boolean;
  root_path?: string;
  vendor_type?: "arista_eapi" | "cisco_nxapi" | string;
  use_ssl?: boolean;
  transport?: "ssh" | "tls" | string;
  datastore?: "running" | "candidate" | string;
  nc_client?: string;
  telnet_encoding?: string;
  telnet_prompt_pattern?: string;
  login_prompt?: string;
  password_prompt?: string;
  snmp_version?: "v2c" | "v3" | string;
  snmp_security_level?: "noAuthNoPriv" | "authNoPriv" | "authPriv" | string;
  snmp_auth_protocol?: "MD5" | "SHA" | "SHA256" | string;
  snmp_priv_protocol?: "DES" | "AES" | "AES128" | string;
  [key: string]: unknown;
}

export interface DeviceExtraRuleItem {
  id: string;
  name: string;
  pattern: string;
  action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  reason?: string;
  enabled?: boolean;
}

export interface RuleGroupItem {
  id: string;
  name: string;
  description: string;
  target_category: string;
  is_builtin: boolean;
  rule_ids: string[];
}

export interface DeviceItem {
  id: string;
  name: string;
  device_type: "cisco_ios" | "huawei_vrp" | "arista_eos" | "linux";
  host: string;
  port: number;
  protocol?: ConnectionProtocol;
  protocol_options?: ProtocolOptions;
  status: "online" | "offline" | "warning";
  cpu_percent: number;
  memory_percent: number;
  bgp_state: string;
  last_snapshot_at: string;
  snapshot_hash: string;
  description: string;
  category?: "network" | "server";
  tags?: string[];
  collector_template?: string;
  rule_groups?: string[];
  extra_rules?: DeviceExtraRuleItem[];
  extra_metadata?: Record<string, any>;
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
  created_at?: string;
  operator: string;
  device_name: string;
  command: string;
  verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: string;
  duration_ms: number;
  recording_id?: string;
  sha256?: string;
}

export interface DryRunCommandResult {
  command: string;
  verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  matched_rule_id?: string;
  matched_rule_name?: string;
  risk_level: string;
  reason?: string;
  duration_us?: number;
}

export interface DryRunResponse {
  overall_verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  highest_risk_level: string;
  results: DryRunCommandResult[];
}

export interface CollectorCommandItem {
  command: string;
  timeout_sec: number;
  is_critical: boolean;
  description?: string | null;
}

export interface CollectorTemplateSummaryItem {
  name: string;
  platform: string;
  description?: string | null;
  command_count: number;
  file_name: string;
}

export interface CollectorTemplateDetailItem {
  name: string;
  platform: string;
  description?: string | null;
  default_timeout_sec: number;
  file_name: string;
  commands: CollectorCommandItem[];
}

