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
  category?: "network" | "server";
  tags?: string[];
  collector_template?: string;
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

export interface DryRunCommandResult {
  command: string;
  verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  matched_rule_id?: string;
  risk_level: string;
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

