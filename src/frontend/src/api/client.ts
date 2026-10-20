import type {
  DeviceItem,
  DeviceExtraRuleItem,
  RuleGroupItem,
  SecurityRuleItem,
  WorkflowRunItem,
  AuditRecordItem,
  DryRunCommandResult,
  DryRunResponse,
  CollectorTemplateSummaryItem,
  CollectorTemplateDetailItem,
  CollectorCommandItem,
} from "../types/models";

export type {
  DeviceExtraRuleItem,
  RuleGroupItem,
  DryRunCommandResult,
  DryRunResponse,
  CollectorTemplateSummaryItem,
  CollectorTemplateDetailItem,
  CollectorCommandItem,
};

class ApiClient {
  private async request(url: string, options: RequestInit = {}): Promise<Response> {
    const token = localStorage.getItem("hz_auth_token");
    const headers = new Headers(options.headers || {});
    if (token && !headers.has("Authorization")) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
      localStorage.removeItem("hz_auth_token");
      localStorage.removeItem("hz_auth_user");
      window.dispatchEvent(new CustomEvent("hz:unauthorized"));
    }
    return res;
  }

  // 1. 设备与资产
  async getDevices(): Promise<DeviceItem[]> {
    const res = await this.request("/api/v1/devices");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch devices`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((d: any) => {
      const explicitTags = Array.isArray(d.extra_metadata?.tags) ? d.extra_metadata.tags : [];
      const derivedTags = [
        d.extra_metadata?.env,
        d.extra_metadata?.vendor,
        d.extra_metadata?.region,
      ].filter(Boolean);
      const combinedTags = Array.from(new Set([...explicitTags, ...derivedTags]));

      return {
        id: String(d.id),
        name: d.name,
        device_type: (["cisco_ios", "huawei_vrp", "arista_eos", "linux"].includes(d.platform)
          ? d.platform
          : d.platform === "ubuntu"
          ? "linux"
          : "linux") as any,
        category: (d.category === "network" ? "network" : "server") as any,
        host: d.ip_address || d.host || "127.0.0.1",
        port: d.port || 22,
        protocol: d.protocol || "ssh",
        protocol_options: d.protocol_options || {},
        status: (d.status === "online" ? "online" : d.status === "warning" ? "warning" : "offline") as any,
        cpu_percent: d.extra_metadata?.cpu_percent ?? 0,
        memory_percent: d.extra_metadata?.memory_percent ?? 0,
        bgp_state: d.extra_metadata?.bgp_state ?? "就绪",
        last_snapshot_at: d.updated_at ? new Date(d.updated_at).toLocaleString() : "暂无",
        snapshot_hash: d.extra_metadata?.snapshot_hash ?? "-",
        description: d.description || "",
        tags: combinedTags,
        collector_template: d.extra_metadata?.collector_template || "",
        rule_groups: Array.isArray(d.extra_metadata?.rule_groups) ? d.extra_metadata.rule_groups : [],
        extra_rules: Array.isArray(d.extra_metadata?.extra_rules) ? d.extra_metadata.extra_rules : [],
        extra_metadata: d.extra_metadata || {},
      };
    });
  }

  async updateDevice(deviceId: string, payload: {
    name?: string;
    ip_address?: string;
    port?: number;
    category?: string;
    platform?: string;
    protocol?: string;
    protocol_options?: Record<string, any>;
    description?: string;
    extra_metadata?: Record<string, any>;
    credentials?: {
      username?: string;
      password?: string;
      token?: string;
      api_key?: string;
      community?: string;
      enable_secret?: string;
      private_key?: string;
      passphrase?: string;
    };
  }): Promise<DeviceItem> {
    const res = await this.request(`/api/v1/devices/${deviceId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `HTTP ${res.status}: Failed to update device`);
    }
    const d = await res.json();
    const explicitTags = Array.isArray(d.extra_metadata?.tags) ? d.extra_metadata.tags : [];
    const derivedTags = [
      d.extra_metadata?.env,
      d.extra_metadata?.vendor,
      d.extra_metadata?.region,
    ].filter(Boolean);
    const combinedTags = Array.from(new Set([...explicitTags, ...derivedTags]));

    return {
      id: String(d.id),
      name: d.name,
      device_type: (["cisco_ios", "huawei_vrp", "arista_eos", "linux"].includes(d.platform)
        ? d.platform
        : "linux") as any,
      category: (d.category === "network" ? "network" : "server") as any,
      host: d.ip_address || "127.0.0.1",
      port: d.port || 22,
      protocol: d.protocol || "ssh",
      protocol_options: d.protocol_options || {},
      status: (d.status === "online" ? "online" : d.status === "warning" ? "warning" : "offline") as any,
      cpu_percent: d.extra_metadata?.cpu_percent ?? 0,
      memory_percent: d.extra_metadata?.memory_percent ?? 0,
      bgp_state: d.extra_metadata?.bgp_state ?? "就绪",
      last_snapshot_at: d.updated_at ? new Date(d.updated_at).toLocaleString() : "暂无",
      snapshot_hash: d.extra_metadata?.snapshot_hash ?? "-",
      description: d.description || "",
      tags: combinedTags,
      collector_template: d.extra_metadata?.collector_template || "",
      rule_groups: Array.isArray(d.extra_metadata?.rule_groups) ? d.extra_metadata.rule_groups : [],
      extra_rules: Array.isArray(d.extra_metadata?.extra_rules) ? d.extra_metadata.extra_rules : [],
      extra_metadata: d.extra_metadata || {},
    };
  }

  async deleteDevice(deviceId: string): Promise<void> {
    const res = await this.request(`/api/v1/devices/${deviceId}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `HTTP ${res.status}: Failed to delete device`);
    }
  }

  async testConnection(deviceId: string): Promise<{
    success: boolean;
    is_alive?: boolean;
    latency_ms: number;
    message: string;
    status?: string;
    error?: string | null;
  }> {
    const res = await this.request(`/api/v1/devices/${deviceId}/test-connection`, { method: "POST" });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Connection probe failed`);
    return res.json();
  }

  async triggerSnapshot(deviceId: string): Promise<{ success: boolean; hash: string; timestamp: string }> {
    const res = await this.request(`/api/v1/devices/${deviceId}/snapshot`, { method: "POST" });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Snapshot failed`);
    return await res.json();
  }

  // 2. 规则引擎
  async getRules(): Promise<SecurityRuleItem[]> {
    const res = await this.request("/api/v1/rules");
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

  async getRuleGroups(): Promise<RuleGroupItem[]> {
    const res = await this.request("/api/v1/rules/groups");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch rule groups`);
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  }

  async createRuleGroup(payload: {
    id?: string;
    name: string;
    description?: string;
    target_category?: string;
    rule_ids?: string[];
  }): Promise<RuleGroupItem> {
    const res = await this.request("/api/v1/rules/groups", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: payload.id,
        name: payload.name,
        description: payload.description || "",
        target_category: payload.target_category || "all",
        rule_ids: payload.rule_ids || [],
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}: Failed to create rule group`);
    }
    return await res.json();
  }

  async deleteRuleGroup(groupId: string): Promise<void> {
    const res = await this.request(`/api/v1/rules/groups/${encodeURIComponent(groupId)}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}: Failed to delete rule group`);
    }
  }

  async createRule(payload: {
    rule_id: string;
    name: string;
    category: "command" | "code";
    platform?: string;
    pattern: string;
    action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
    risk_level?: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
    description?: string;
    enabled?: boolean;
  }): Promise<SecurityRuleItem> {
    const res = await this.request("/api/v1/rules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        rule_id: payload.rule_id,
        name: payload.name,
        category: payload.category,
        platform: payload.platform || "all",
        pattern: payload.pattern,
        action: payload.action,
        risk_level: payload.risk_level || "HIGH",
        description: payload.description || "",
        enabled: payload.enabled ?? true,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}: Failed to create rule`);
    }
    const r = await res.json();
    return {
      id: String(r.id),
      rule_id: r.rule_id,
      rule_type: (r.category === "code" ? "code" : "command") as any,
      device_type: r.platform || "all",
      pattern: r.pattern,
      action: r.action as any,
      risk_level: r.risk_level as any,
      description: r.description || r.name || "",
      enabled: Boolean(r.enabled),
    };
  }

  async updateRule(
    ruleId: string,
    payload: {
      name?: string;
      category?: "command" | "code";
      platform?: string;
      pattern?: string;
      action?: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
      risk_level?: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
      description?: string;
      enabled?: boolean;
    }
  ): Promise<SecurityRuleItem> {
    const res = await this.request(`/api/v1/rules/${ruleId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}: Failed to update rule`);
    }
    const r = await res.json();
    return {
      id: String(r.id),
      rule_id: r.rule_id,
      rule_type: (r.category === "code" ? "code" : "command") as any,
      device_type: r.platform || "all",
      pattern: r.pattern,
      action: r.action as any,
      risk_level: r.risk_level as any,
      description: r.description || r.name || "",
      enabled: Boolean(r.enabled),
    };
  }

  async deleteRule(ruleId: string): Promise<void> {
    const res = await this.request(`/api/v1/rules/${ruleId}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}: Failed to delete rule`);
    }
  }

  async syncRules(direction: "db_to_yaml" | "yaml_to_db"): Promise<{ success: boolean; count: number; message: string }> {
    const res = await this.request(`/api/v1/rules/sync?direction=${encodeURIComponent(direction)}`, {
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

  async dryRun(
    commands: string[],
    deviceId?: number | string | null,
    ruleGroups?: string[] | null,
    extraRules?: any[] | null
  ): Promise<DryRunResponse> {
    const res = await this.request("/api/v1/rules/dry-run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        commands,
        device_id: deviceId ? Number(deviceId) : undefined,
        rule_groups: ruleGroups && ruleGroups.length > 0 ? ruleGroups : undefined,
        extra_rules: extraRules && extraRules.length > 0 ? extraRules : undefined,
      }),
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
        matched_rule_name: d.matched_rule_name,
        risk_level: d.risk_level || "LOW",
        reason: d.reason,
        duration_us: d.duration_us,
      })),
    };
  }

  // 3. 执行流与审批
  async getRuns(): Promise<WorkflowRunItem[]> {
    const res = await this.request("/api/v1/runs");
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
      return {
        id: r.trace_id,
        trace_id: r.trace_id,
        name: r.error_summary ? `生产工单: ${r.trace_id}` : `工单变更 #${r.trace_id.substring(0, 8)}`,
        target_device: `Device #${r.device_id}`,
        operator: r.operator,
        created_at: new Date(r.created_at).toLocaleString(),
        status: runStatus,
        steps: [
          { name: "环境前置快照采集", status: p >= 20 ? "completed" : "running", detail: "SHA-256 快照哈希检验" },
          { name: "安全规则离线预检", status: p >= 40 ? "completed" : p >= 20 ? "running" : "pending", detail: "Dry-Run 规则沙箱" },
          { name: "安全审批挂起", status: r.status === "AWAITING_APPROVAL" ? "suspended" : p >= 60 ? "completed" : "pending", detail: r.status === "AWAITING_APPROVAL" ? "等待操作员审批" : "规则评估通过" },
          { name: "设备适配层配置下发", status: p >= 80 ? "completed" : p >= 60 ? "running" : "pending", detail: "远程配置下发" },
          { name: "环境后置核验与配置回滚", status: p >= 100 ? "completed" : p >= 80 ? "running" : "pending", detail: "后置防漂移校验" },
        ],
        pending_approval: r.status === "AWAITING_APPROVAL" ? {
          approval_id: r.trace_id,
          command: r.pending_command || "待审批高危配置变更",
          risk_level: r.pending_risk || "HIGH",
          matched_rule: r.matched_rule || "CMD_APPROVAL_HIGH_RISK",
          reason: r.error_summary || "变更触发高危规则审批",
          requested_at: new Date(r.updated_at || r.created_at).toLocaleTimeString(),
        } : undefined,
      };
    });
  }

  async approveGate(approvalId: string): Promise<{ success: boolean; message: string }> {
    const res = await this.request(`/api/v1/approvals/${approvalId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        decision: "APPROVED",
        approver: "admin",
        reason: "Web HUD Operator Approval",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Approval failed`);
    return { success: true, message: `工单 ${approvalId} 已放行` };
  }

  async rejectGate(approvalId: string): Promise<{ success: boolean; message: string }> {
    const res = await this.request(`/api/v1/approvals/${approvalId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        decision: "REJECTED",
        approver: "admin",
        reason: "Web HUD Operator Rejection",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Rejection failed`);
    return { success: true, message: `工单 ${approvalId} 已驳回` };
  }

  async confirmRollback(runId: string): Promise<{ success: boolean; message: string }> {
    const res = await this.request(`/api/v1/runs/${runId}/rollback-confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        confirmed: true,
        operator: "admin",
        reason: "Web HUD Manual Rollback Trigger",
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Confirm rollback failed`);
    return { success: true, message: `已确认启动配置回滚` };
  }

  // 4. 审计日志
  async getAuditLogs(): Promise<AuditRecordItem[]> {
    const res = await this.request("/api/v1/audit-logs");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch audit logs`);
    const data = await res.json();
    const rawItems = Array.isArray(data) ? data : (data.items || []);
    return rawItems.map((log: any) => ({
      id: String(log.id),
      timestamp: log.created_at ? new Date(log.created_at).toLocaleString() : new Date().toLocaleString(),
      created_at: log.created_at || undefined,
      operator: log.operator,
      device_name: log.device_id ? `Device #${log.device_id}` : "Cluster",
      command: log.command,
      verdict: (log.judgment_action || "ALLOW") as any,
      risk_level: log.judgment_action === "BLOCK" ? "CRITICAL" : log.judgment_action === "REQUIRE_APPROVAL" ? "HIGH" : "LOW",
      duration_ms: log.duration_ms || 10,
      recording_id: log.log_file_path || undefined,
      sha256: log.trace_id ? `sha256:${log.trace_id.substring(0, 16)}` : undefined,
    }));
  }

  // 5. AI Agent 流式对话
  async streamAgentChat(
    payload: AgentChatPayload,
    callbacks: AgentStreamCallbacks,
    signal?: AbortSignal,
  ): Promise<void> {
    const res = await this.request("/api/v1/agent/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    });

    if (!res.ok) {
      const errText = await res.text();
      const err = new Error(`HTTP ${res.status}: ${errText}`);
      callbacks.onError?.(err);
      throw err;
    }

    if (!res.body) {
      const err = new Error("Response body is null");
      callbacks.onError?.(err);
      throw err;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        let currentEvent = "";
        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed) {
            currentEvent = "";
            continue;
          }
          if (trimmed.startsWith("event:")) {
            currentEvent = trimmed.slice(6).trim();
          } else if (trimmed.startsWith("data:")) {
            const dataStr = trimmed.slice(5).trim();
            try {
              const dataObj = JSON.parse(dataStr);
              if (currentEvent === "meta") {
                callbacks.onMeta?.(dataObj);
              } else if (currentEvent === "delta") {
                callbacks.onDelta?.(dataObj.content || "");
              } else if (currentEvent === "tool_start") {
                callbacks.onToolStart?.(dataObj);
              } else if (currentEvent === "tool_call") {
                callbacks.onToolCall?.(dataObj);
              } else if (currentEvent === "tool_result") {
                callbacks.onToolResult?.(dataObj);
              } else if (currentEvent === "subagent_delta") {
                callbacks.onSubagentDelta?.(dataObj);
              } else if (currentEvent === "ticket") {
                callbacks.onTicket?.(dataObj);
              } else if (currentEvent === "gate") {
                callbacks.onGate?.(dataObj);
              } else if (currentEvent === "done") {
                callbacks.onDone?.(dataObj);
              }
            } catch {
              // Ignore non-json or incomplete chunk
            }
          }
        }
      }
    } catch (err: any) {
      if (err.name === "AbortError") {
        return;
      }
      callbacks.onError?.(err);
      throw err;
    }
  }

  // 6. AI Agent 会话管理
  async getChatSessions(limit = 50, offset = 0): Promise<ChatSessionPage> {
    const res = await this.request(`/api/v1/agent/sessions?limit=${limit}&offset=${offset}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch chat sessions`);
    return await res.json();
  }

  async getChatSession(sessionId: string): Promise<ChatSessionDetail> {
    const res = await this.request(`/api/v1/agent/sessions/${sessionId}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch chat session ${sessionId}`);
    return await res.json();
  }

  async createChatSession(payload: {
    title?: string;
    agent_mode?: string;
    target_device_id?: number | null;
  }): Promise<ChatSessionSummary> {
    const res = await this.request("/api/v1/agent/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to create chat session`);
    return await res.json();
  }

  async updateChatSession(
    sessionId: string,
    payload: { title?: string; is_archived?: boolean },
  ): Promise<ChatSessionSummary> {
    const res = await this.request(`/api/v1/agent/sessions/${sessionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to update chat session ${sessionId}`);
    return await res.json();
  }

  async deleteChatSession(sessionId: string): Promise<void> {
    const res = await this.request(`/api/v1/agent/sessions/${sessionId}`, {
      method: "DELETE",
    });
    if (!res.ok && res.status !== 204) {
      throw new Error(`HTTP ${res.status}: Failed to delete chat session ${sessionId}`);
    }
  }

  // 7. 采集器模板 (Collector Templates)
  async getCollectorTemplates(): Promise<CollectorTemplateSummaryItem[]> {
    const res = await this.request("/api/v1/collectors");
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch collector templates`);
    return await res.json();
  }

  async getCollectorTemplateDetail(name: string): Promise<CollectorTemplateDetailItem> {
    const res = await this.request(`/api/v1/collectors/${encodeURIComponent(name)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}: Failed to fetch collector template '${name}'`);
    return await res.json();
  }

  // 8. 认证与用户管理
  async login(payload: { username: string; password: string }) {
    const res = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "用户名或密码错误");
    }
    return await res.json();
  }

  async getMe() {
    const res = await this.request("/api/v1/auth/me");
    if (!res.ok) throw new Error("获取用户信息失败");
    return await res.json();
  }

  async updateMyPassword(payload: { old_password: string; new_password: string }) {
    const res = await this.request("/api/v1/auth/me/password", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "修改密码失败");
    }
    return await res.json();
  }

  async getSecuritySettings() {
    const res = await this.request("/api/v1/settings/security");
    if (!res.ok) throw new Error("获取安全设置失败");
    return await res.json();
  }

  async updateSecuritySettings(payload: { allow_user_password_change: boolean }) {
    const res = await this.request("/api/v1/settings/security", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "更新安全设置失败");
    }
    return await res.json();
  }

  async getUsers() {
    const res = await this.request("/api/v1/users");
    if (!res.ok) throw new Error("获取用户列表失败");
    return await res.json();
  }

  async createUser(payload: { username: string; password: string; role?: string; allow_password_change?: boolean }) {
    const res = await this.request("/api/v1/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "创建用户失败");
    }
    return await res.json();
  }

  async updateUser(userId: number, payload: { role?: string; is_active?: boolean; allow_password_change?: boolean }) {
    const res = await this.request(`/api/v1/users/${userId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "更新用户信息失败");
    }
    return await res.json();
  }

  async deleteUser(userId: number) {
    const res = await this.request(`/api/v1/users/${userId}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "删除用户失败");
    }
    return await res.json();
  }

  async resetUserPassword(userId: number, payload: { new_password: string }) {
    const res = await this.request(`/api/v1/users/${userId}/password`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "重置用户密码失败");
    }
    return await res.json();
  }
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  agent_mode: string;
  target_device_id?: number | null;
  message_count: number;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface ChatSessionDetail extends ChatSessionSummary {
  summary?: string | null;
  messages: Array<{
    id: string;
    session_id: string;
    sequence: number;
    role: "user" | "assistant" | "system";
    content: string;
    reasoning_content?: string | null;
    extra_metadata?: Record<string, any>;
    created_at: string;
  }>;
}

export interface ChatSessionPage {
  items: ChatSessionSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface AgentChatPayload {
  message: string;
  session_id?: string | null;
  agent_mode?: "single" | "dual";
  target_device_id?: number | string | null;
  history?: Array<{ role: string; content: string }>;
  llm_config?: {
    endpoint?: string;
    api_key?: string;
    model?: string;
  };
  skills?: string[];
  custom_skills?: Array<{
    id?: string;
    name: string;
    description?: string;
    content: string;
  }>;
}

export interface AgentStreamCallbacks {
  onMeta?: (meta: { session_id?: string; agent_role: string; agent_name: string; target_device?: string }) => void;
  onDelta?: (delta: string) => void;
  onToolStart?: (toolStart: {
    tool_name: string;
    arguments: Record<string, any>;
    tool_call_id: string;
    status: string;
  }) => void;
  onToolCall?: (toolCall: {
    tool_name: string;
    arguments: Record<string, any>;
    tool_call_id: string;
  }) => void;
  onToolResult?: (toolResult: {
    tool_name: string;
    result: Record<string, any>;
    tool_call_id: string;
    duration_ms?: number;
  }) => void;
  onSubagentDelta?: (data: {
    delta: string;
    role: string;
    specialist_name: string;
  }) => void;
  onTicket?: (ticket: {
    trace_id: string;
    device_id: number;
    device_name?: string;
    title: string;
    commands_count: number;
    status: string;
  }) => void;
  onGate?: (gate: {
    gate_id: string;
    verdict: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
    risk_level: string;
    matched_rule: string;
    command: string;
  }) => void;
  onDone?: (done: { finish_reason: string; error_message?: string }) => void;
  onError?: (err: Error) => void;
}

export const api = new ApiClient();

