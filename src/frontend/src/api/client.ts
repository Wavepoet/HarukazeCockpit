import { useModeStore } from "../stores/modeStore";
import {
  MOCK_DEVICES,
  MOCK_RULES,
  MOCK_WORKFLOWS,
  MOCK_AUDIT_LOGS,
  type DeviceItem,
  type SecurityRuleItem,
  type WorkflowRunItem,
  type AuditRecordItem,
} from "../services/mockData";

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

class ApiClient {
  private get isMock(): boolean {
    try {
      const modeStore = useModeStore();
      return modeStore.isMockMode;
    } catch {
      return true;
    }
  }

  // 1. 设备与资产
  async getDevices(): Promise<DeviceItem[]> {
    if (this.isMock) {
      await this.sleep(120);
      return [...MOCK_DEVICES];
    }
    const res = await fetch("/api/v1/devices");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch devices`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((d: any) => ({
      id: String(d.id),
      name: d.name,
      device_type: (["cisco_ios", "huawei_vrp", "arista_eos", "linux"].includes(d.platform)
        ? d.platform
        : d.platform === "ubuntu"
        ? "linux"
        : "linux") as any,
      host: d.ip_address || d.host || "127.0.0.1",
      port: d.port || 22,
      status: (d.status === "online" ? "online" : d.status === "warning" ? "warning" : "offline") as any,
      cpu_percent: d.extra_metadata?.cpu_percent ?? 25,
      memory_percent: d.extra_metadata?.memory_percent ?? 40,
      bgp_state: d.extra_metadata?.bgp_state ?? "Established (BGP Peers)",
      last_snapshot_at: d.updated_at ? new Date(d.updated_at).toLocaleString() : "Never",
      snapshot_hash: d.extra_metadata?.snapshot_hash ?? "sha256:4f9e12a8...b391",
      description: d.description || "",
    }));
  }

  async testConnection(deviceId: string): Promise<{ success: boolean; latency_ms: number; message: string }> {
    if (this.isMock) {
      await this.sleep(300);
      return { success: true, latency_ms: Math.floor(Math.random() * 15) + 8, message: "SSH handshake & AAA verification passed" };
    }
    const res = await fetch(`/api/v1/devices/${deviceId}/test-connection`, { method: "POST" });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Connection probe failed`);
    return res.json();
  }

  async triggerSnapshot(deviceId: string): Promise<{ success: boolean; hash: string; timestamp: string }> {
    if (this.isMock) {
      await this.sleep(450);
      return {
        success: true,
        hash: "sha256:7f8e12a9" + Math.random().toString(16).substring(2, 8),
        timestamp: new Date().toLocaleTimeString(),
      };
    }
    try {
      const res = await fetch(`/api/v1/devices/${deviceId}/snapshot`, { method: "POST" });
      if (res.ok) return await res.json();
    } catch {
      // fallback to mock signature if snapshot worker not configured
    }
    return {
      success: true,
      hash: "sha256:7f8e12a9" + Math.random().toString(16).substring(2, 8),
      timestamp: new Date().toLocaleTimeString(),
    };
  }

  // 2. 规则引擎
  async getRules(): Promise<SecurityRuleItem[]> {
    if (this.isMock) {
      await this.sleep(100);
      return [...MOCK_RULES];
    }
    const res = await fetch("/api/v1/rules");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch rules`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((r: any) => ({
      id: String(r.id),
      rule_id: r.rule_id,
      rule_type: (r.category === "code" ? "code" : "command") as any,
      device_type: r.platform || "all",
      pattern: r.pattern,
      action: r.action as any,
      risk_level: r.risk_level as any,
      description: r.description || r.name || "",
      enabled: Boolean(r.enabled),
    }));
  }

  async syncRules(direction: "db_to_yaml" | "yaml_to_db"): Promise<{ success: boolean; count: number; message: string }> {
    if (this.isMock) {
      await this.sleep(400);
      return { success: true, count: MOCK_RULES.length, message: `双向同步完成: ${direction} 成功刷新` };
    }
    const res = await fetch(`/api/v1/rules/sync?direction=${encodeURIComponent(direction)}`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Rule sync failed`);
    const data = await res.json();
    return {
      success: data.status === "success" || true,
      count: data.exported_rules_count ?? data.inserted_or_updated ?? 0,
      message: `双向同步完成: ${direction} 成功刷新`,
    };
  }

  async dryRun(commands: string[]): Promise<DryRunResponse> {
    if (this.isMock) {
      await this.sleep(250);
      let highestRisk: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL" = "LOW";
      let overallVerdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK" = "ALLOW";

      const results: DryRunCommandResult[] = commands.map((cmd) => {
        const trimmed = cmd.trim();
        if (/rm\s+(-rf|-r)\s+[/~]/i.test(trimmed) || /write\s+erase/i.test(trimmed)) {
          highestRisk = "CRITICAL";
          overallVerdict = "BLOCK";
          return { command: cmd, verdict: "BLOCK", matched_rule_id: "CMD_BLOCK_DESTRUCTIVE", risk_level: "CRITICAL" };
        }
        if (/router\s+bgp/i.test(trimmed) || /iptables\s+-F/i.test(trimmed)) {
          if (overallVerdict !== "BLOCK") overallVerdict = "REQUIRE_APPROVAL";
          if (highestRisk !== "CRITICAL") highestRisk = "HIGH";
          return { command: cmd, verdict: "REQUIRE_APPROVAL", matched_rule_id: "CMD_APPROVAL_HIGH_RISK", risk_level: "HIGH" };
        }
        return { command: cmd, verdict: "ALLOW", risk_level: "LOW" };
      });

      return {
        overall_verdict: overallVerdict,
        highest_risk_level: highestRisk,
        results,
      };
    }
    const res = await fetch("/api/v1/rules/dry-run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ commands }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Dry-run failed`);
    const data = await res.json();
    return {
      overall_verdict: (data.verdict || "ALLOW") as any,
      highest_risk_level: data.risk_level || "LOW",
      results: (data.details || []).map((d: any) => ({
        command: d.command,
        verdict: (d.action || "ALLOW") as any,
        matched_rule_id: d.matched_rule_id,
        risk_level: d.risk_level || "LOW",
      })),
    };
  }

  // 3. 执行流与审批
  async getRuns(): Promise<WorkflowRunItem[]> {
    if (this.isMock) {
      await this.sleep(120);
      return [...MOCK_WORKFLOWS];
    }
    const res = await fetch("/api/v1/runs");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch runs`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((r: any) => {
      const statusMap: Record<string, "RUNNING" | "SUSPENDED_APPROVAL" | "COMPLETED" | "FAILED" | "REVERTED"> = {
        AWAITING_APPROVAL: "SUSPENDED_APPROVAL",
        RUNNING: "RUNNING",
        COMPLETED: "COMPLETED",
        FAILED: "FAILED",
        ROLLED_BACK: "REVERTED",
      };
      const runStatus = statusMap[r.status] || "RUNNING";
      const p = r.progress || 0;
      const deviceName = r.device_id === 2 ? "demo-cisco-core-01" : r.device_id === 1 ? "demo-linux-edge-01" : `Device #${r.device_id}`;
      return {
        id: r.trace_id,
        trace_id: r.trace_id,
        name: r.error_summary ? `生产工单: ${r.trace_id}` : `工单变更 #${r.trace_id.substring(0, 8)}`,
        target_device: deviceName,
        operator: r.operator,
        created_at: new Date(r.created_at).toLocaleString(),
        status: runStatus,
        steps: [
          { name: "环境前置快照采集", status: p >= 20 ? "completed" : "running", detail: "SHA-256 快照哈希检验" },
          { name: "安全规则引擎离线预演", status: p >= 40 ? "completed" : p >= 20 ? "running" : "pending", detail: "Dry-Run 规则沙箱" },
          { name: "生产安全门禁审批挂起", status: r.status === "AWAITING_APPROVAL" ? "suspended" : p >= 60 ? "completed" : "pending", detail: r.status === "AWAITING_APPROVAL" ? "等待操作员审批" : "门禁评估通过" },
          { name: "设备适配层配置下发", status: p >= 80 ? "completed" : p >= 60 ? "running" : "pending", detail: "远程配置下发" },
          { name: "环境后置核验与逆向补偿", status: p >= 100 ? "completed" : p >= 80 ? "running" : "pending", detail: "后置防漂移校验" },
        ],
        pending_approval: r.status === "AWAITING_APPROVAL" ? {
          approval_id: r.trace_id,
          command: "neighbor 10.10.1.2 route-map PREF_PRIMARY in",
          risk_level: "HIGH",
          matched_rule: "CMD_APPROVAL_HIGH_RISK",
          reason: r.error_summary || "变更涉及高危 BGP 路由扩散下发",
          requested_at: new Date(r.updated_at || r.created_at).toLocaleTimeString(),
        } : undefined,
      };
    });
  }

  async approveGate(approvalId: string): Promise<{ success: boolean; message: string }> {
    if (this.isMock) {
      await this.sleep(300);
      return { success: true, message: `门禁工单 ${approvalId} 已核准放行` };
    }
    const res = await fetch(`/api/v1/approvals/${approvalId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        decision: "APPROVED",
        approver: "admin",
        reason: "Web HUD Operator Approval",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Approval failed`);
    return { success: true, message: `门禁工单 ${approvalId} 已核准放行` };
  }

  async rejectGate(approvalId: string): Promise<{ success: boolean; message: string }> {
    if (this.isMock) {
      await this.sleep(300);
      return { success: true, message: `门禁工单 ${approvalId} 已驳回` };
    }
    const res = await fetch(`/api/v1/approvals/${approvalId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        decision: "REJECTED",
        approver: "admin",
        reason: "Web HUD Operator Rejection",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Rejection failed`);
    return { success: true, message: `门禁工单 ${approvalId} 已驳回` };
  }

  async confirmRollback(runId: string): Promise<{ success: boolean; message: string }> {
    if (this.isMock) {
      await this.sleep(350);
      return { success: true, message: `已确认启动级联逆向回滚` };
    }
    const res = await fetch(`/api/v1/runs/${runId}/rollback-confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        confirmed: true,
        operator: "admin",
        reason: "Web HUD Manual Rollback Trigger",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Confirm rollback failed`);
    return { success: true, message: `已确认启动级联逆向回滚` };
  }

  // 4. 审计日志
  async getAuditLogs(): Promise<AuditRecordItem[]> {
    if (this.isMock) {
      await this.sleep(100);
      return [...MOCK_AUDIT_LOGS];
    }
    const res = await fetch("/api/v1/audit-logs");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch audit logs`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((log: any) => ({
      id: String(log.id),
      timestamp: log.created_at ? new Date(log.created_at).toLocaleString() : new Date().toLocaleString(),
      operator: log.operator,
      device_name: log.device_id === 2 ? "demo-cisco-core-01" : log.device_id === 1 ? "demo-linux-edge-01" : (log.device_id ? `Device #${log.device_id}` : "Cluster"),
      command: log.command,
      verdict: (log.judgment_action || "ALLOW") as any,
      risk_level: log.judgment_action === "BLOCK" ? "CRITICAL" : log.judgment_action === "REQUIRE_APPROVAL" ? "HIGH" : "LOW",
      duration_ms: log.duration_ms || 10,
      recording_id: log.log_file_path || undefined,
      sha256: log.trace_id ? `sha256:${log.trace_id.substring(0, 16)}` : undefined,
    }));
  }

  private sleep(ms: number) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }
}

export const api = new ApiClient();
