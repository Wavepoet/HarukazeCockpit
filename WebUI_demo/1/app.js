/* ==========================================================================
   hzrukazeCockpit Web UI Script - Notion Style Micro-Interactions
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initNavTabs();
  initChatDock();
  initManualTerminal();
});

/* --------------------------------------------------------------------------
   1. Notion 风格轻量 Tab 导航器
   -------------------------------------------------------------------------- */
function initNavTabs() {
  const tabs = document.querySelectorAll(".nav-tab-btn");
  const pill = document.querySelector(".tab-slider-pill");
  const views = document.querySelectorAll(".view-panel");

  function updatePill(activeTab) {
    if (!activeTab || !pill) return;
    pill.style.left = `${activeTab.offsetLeft}px`;
    pill.style.width = `${activeTab.offsetWidth}px`;
  }

  const initial = document.querySelector(".nav-tab-btn.active") || tabs[0];
  if (initial) {
    updatePill(initial);
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      updatePill(tab);

      const targetId = tab.getAttribute("data-target");
      views.forEach((view) => {
        if (view.id === targetId) {
          view.classList.add("active");
        } else {
          view.classList.remove("active");
        }
      });
    });
  });

  window.addEventListener("resize", () => {
    const current = document.querySelector(".nav-tab-btn.active");
    if (current) updatePill(current);
  });

  // 顶栏待审批按钮快速跳到执行流视窗
  const topApprovalBtn = document.getElementById("btnTopApproval");
  if (topApprovalBtn) {
    topApprovalBtn.addEventListener("click", () => {
      const runsTab = document.querySelector('[data-target="view-runs"]');
      if (runsTab) runsTab.click();
    });
  }
}

/* --------------------------------------------------------------------------
   2. 首页 Agent 协同会话流与交互 Dock (Notion Document Stream)
   -------------------------------------------------------------------------- */
function initChatDock() {
  const input = document.getElementById("dockInput");
  const sendBtn = document.getElementById("dockSendBtn");
  const stream = document.getElementById("chatStream");
  const dockTags = document.querySelectorAll(".dock-tag");

  if (!input || !stream) return;

  function appendUserMessage(text) {
    const row = document.createElement("div");
    row.className = "chat-row group";
    row.innerHTML = `
      <div class="drag-handle" title="拖拽或菜单">⋮⋮</div>
      <div class="user-msg-box">
        ${escapeHtml(text)}
      </div>
    `;
    stream.appendChild(row);
    stream.scrollTop = stream.scrollHeight;
  }

  function appendAgentReply(agentType, text, codeBlock = null) {
    const row = document.createElement("div");
    row.className = "chat-row group";
    const timestamp = new Date().toTimeString().split(" ")[0];
    const isNet = agentType === "net";

    let codeHtml = "";
    if (codeBlock) {
      codeHtml = `
        <div class="code-preview-block">
          <div class="code-header">
            <span>${escapeHtml(codeBlock.title)}</span>
            <span>SHA-256: 4f9e12...</span>
          </div>
          <pre class="code-content">${escapeHtml(codeBlock.code)}</pre>
        </div>
      `;
    }

    row.innerHTML = `
      <div class="drag-handle" title="拖拽或菜单">⋮⋮</div>
      <div class="agent-response-card">
        <div class="agent-card-header">
          <div class="agent-identity">
            <span class="notion-tag ${isNet ? 'notion-tag-red' : 'notion-tag-green'}">
              ${isNet ? '网络设备 Agent' : '服务器主机 Agent'}
            </span>
            <span class="notion-tag notion-tag-gray">${isNet ? 'SW-CORE-01 (cisco_ios)' : 'SRV-APP-PROD-01 (linux)'}</span>
          </div>
          <div class="card-timestamp">${timestamp}</div>
        </div>
        <div class="agent-narrative">
          ${text}
        </div>
        ${codeHtml}
      </div>
    `;
    stream.appendChild(row);
    stream.scrollTop = stream.scrollHeight;
  }

  function handleSend() {
    const val = input.value.trim();
    if (!val) return;

    appendUserMessage(val);
    input.value = "";

    // 模拟 Agent 接收后流式响应
    setTimeout(() => {
      if (val.includes("回滚") || val.includes("快照")) {
        appendAgentReply(
          "net",
          "已在本地数据目录 <code>data/snapshots/</code> 中检索到最近的配置差异快照。根据零漂移核验基准，当前可随时调度整机覆盖回退（configure replace）：",
          {
            title: "CASCADE ROLLBACK PLAN",
            code: "! 准备执行整机逆向覆盖\narchive config rollback to flash:clean-backup.cfg\n! 若覆盖失败，沙箱将自动提取 ciscoconfparse 逆向 no 脚本"
          }
        );
      } else if (val.includes("服务器") || val.includes("Linux") || val.includes("链路")) {
        appendAgentReply(
          "svr",
          "已调取 Linux 服务器集群网络拓扑。主机侧 <code>/etc/network/interfaces</code> 与 iptables 规则处于基线状态，无任何丢包告警。"
        );
      } else {
        appendAgentReply(
          "net",
          `收到运维意图："${escapeHtml(val)}"。已启动瞬态沙箱（SandboxExecutionService）对语法合法性与安全规则池（RuleEngine）进行全行预扫，当前未命中硬阻断规则。`
        );
      }
    }, 350);
  }

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      handleSend();
    }
  });

  if (sendBtn) {
    sendBtn.addEventListener("click", handleSend);
  }

  // 快捷标签点击
  dockTags.forEach((tag) => {
    tag.addEventListener("click", () => {
      input.value = `执行 SW-CORE-01 的 ${tag.textContent.replace('@', '')} 诊断`;
      input.focus();
    });
  });
}

/* --------------------------------------------------------------------------
   3. 行内安全审批决策处理 (Notion 柔和状态反馈)
   -------------------------------------------------------------------------- */
window.handleDecision = function (action) {
  const card = document.getElementById("inlineApprovalCard");
  const badge = document.querySelector(".badge-count");
  const topBadge = document.getElementById("btnTopApproval");

  if (!card) return;

  if (action === "approve") {
    card.style.borderColor = "var(--notion-green)";
    card.style.backgroundColor = "var(--notion-green-bg)";
    card.innerHTML = `
      <div style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--notion-green);">
        <span style="font-weight:600;">✓ 已核准放行</span>
        <span style="color:var(--text-secondary); font-size:12px;">已向 Temporal 注入决策信号 (Signal: approval_decision -> APPROVED)，长任务工作流恢复调度执行。</span>
      </div>
    `;
  } else {
    card.style.borderColor = "var(--border-subtle)";
    card.style.backgroundColor = "var(--bg-hover)";
    card.innerHTML = `
      <div style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--text-secondary);">
        <span style="font-weight:600;">✕ 已驳回操作</span>
        <span style="font-size:12px;">已终止该指令的下发，审计日志已记录 REJECTED 动作。</span>
      </div>
    `;
  }

  // 消除待审批标记
  if (badge) badge.textContent = "0";
  if (topBadge) {
    topBadge.style.opacity = "0.5";
    topBadge.style.cursor = "default";
  }
};

/* --------------------------------------------------------------------------
   4. 手动终端 (Web-PTY) 回退控制台
   -------------------------------------------------------------------------- */
function initManualTerminal() {
  const input = document.getElementById("manualTermInput");
  const body = document.getElementById("manualTermBody");

  if (!input || !body) return;

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const cmd = input.value.trim();
      if (!cmd) return;

      const p = document.createElement("div");
      p.innerHTML = `<span style="color:var(--notion-red); font-weight:600;">admin@sw-core-01#</span> ${escapeHtml(cmd)}`;
      body.appendChild(p);

      const res = document.createElement("div");
      res.style.color = "var(--text-secondary)";
      res.style.marginBottom = "8px";

      if (cmd === "ls" || cmd.startsWith("show")) {
        res.innerHTML = `GigabitEthernet0/0 is up, line protocol is up (connected)<br>Hardware is Gigabit Ethernet, address is 0050.56a1.2b3c`;
      } else {
        res.innerHTML = `[Pty dispatch completed with exit_code: 0, duration: 8.4ms]`;
      }

      body.appendChild(res);
      body.scrollTop = body.scrollHeight;
      input.value = "";
    }
  });
}

function escapeHtml(str) {
  return str.replace(/[&<>"']/g, (m) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[m]));
}
