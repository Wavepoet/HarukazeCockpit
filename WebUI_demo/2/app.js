/* ==========================================================================
   hzrukazeCockpit Web UI Script - Warm Dashboard Left Sidebar Interactions
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const { updatePill } = initNavTabs();
  initSidebarCollapse(updatePill);
  initChatDock();
  initManualTerminal();
});

/* --------------------------------------------------------------------------
   1. 左侧边栏垂直导航器 (带平滑垂直弹簧滑块与视图级联滑入)
   -------------------------------------------------------------------------- */
function initNavTabs() {
  const tabs = document.querySelectorAll(".nav-tab-btn");
  const pill = document.querySelector(".nav-slider-pill");
  const views = document.querySelectorAll(".view-panel");

  function updatePill(activeTab) {
    const current = activeTab || document.querySelector(".nav-tab-btn.active");
    if (!current || !pill) return;
    pill.style.top = `${current.offsetTop}px`;
    pill.style.height = `${current.offsetHeight}px`;
  }

  const initial = document.querySelector(".nav-tab-btn.active") || tabs[0];
  if (initial) {
    // 延迟一帧等待 DOM 布局尺寸计算完毕
    setTimeout(() => {
      updatePill(initial);
    }, 50);
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      if (tab.classList.contains("active")) return;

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
    updatePill();
  });

  // 侧边栏待审批按钮快速跳到执行流视窗并平滑过渡
  const topApprovalBtn = document.getElementById("btnTopApproval");
  if (topApprovalBtn) {
    topApprovalBtn.addEventListener("click", () => {
      const runsTab = document.querySelector('[data-target="view-runs"]');
      if (runsTab) runsTab.click();
    });
  }

  return { updatePill };
}

/* --------------------------------------------------------------------------
   1.1 侧边栏收缩 / 展开与视口自适应 (Collapsible Sidebar Rail)
   -------------------------------------------------------------------------- */
function initSidebarCollapse(updatePill) {
  const sidebar = document.querySelector(".cockpit-sidebar");
  const toggleBtn = document.getElementById("sidebarToggleBtn");
  if (!sidebar || !toggleBtn) return;

  const BREAKPOINT = 1024;
  let userManualOverride = null; // null: 随窗口尺寸自适应; true: 手动展开; false: 手动收缩

  function applyState(collapsed, isManual = false) {
    if (collapsed) {
      sidebar.classList.add("collapsed");
      sidebar.classList.remove("manually-expanded");
      toggleBtn.setAttribute("title", "展开侧边栏");
      toggleBtn.setAttribute("aria-label", "展开侧边栏");
    } else {
      sidebar.classList.remove("collapsed");
      if (window.innerWidth <= BREAKPOINT) {
        sidebar.classList.add("manually-expanded");
      } else {
        sidebar.classList.remove("manually-expanded");
      }
      toggleBtn.setAttribute("title", "收起侧边栏");
      toggleBtn.setAttribute("aria-label", "收起侧边栏");
    }

    if (isManual) {
      userManualOverride = !collapsed;
    }

    // 在宽度 320ms 过渡期间和完成之后重新校准导航滑动块位置
    if (typeof updatePill === "function") {
      setTimeout(updatePill, 160);
      setTimeout(updatePill, 340);
    }
  }

  // 初始检查视口尺寸：小屏自动收缩
  if (window.innerWidth <= BREAKPOINT) {
    applyState(true, false);
  } else {
    applyState(false, false);
  }

  // 用户点击按钮手动切换
  toggleBtn.addEventListener("click", () => {
    const isCurrentlyCollapsed = sidebar.classList.contains("collapsed") ||
      (window.innerWidth <= BREAKPOINT && !sidebar.classList.contains("manually-expanded"));
    applyState(!isCurrentlyCollapsed, true);
  });

  // 响应窗口尺寸变化：当无强制手动覆盖时根据视口自动收起/展开
  let lastWidth = window.innerWidth;
  window.addEventListener("resize", () => {
    const currentWidth = window.innerWidth;
    if (currentWidth <= BREAKPOINT && lastWidth > BREAKPOINT) {
      // 从宽屏缩至小屏时，自动收起
      if (userManualOverride !== true) {
        applyState(true, false);
      }
    } else if (currentWidth > BREAKPOINT && lastWidth <= BREAKPOINT) {
      // 从小屏扩至宽屏时，恢复展开
      if (userManualOverride !== false) {
        applyState(false, false);
      }
    }
    lastWidth = currentWidth;
  });
}

/* --------------------------------------------------------------------------
   2. 首页 Agent 会话流、打字思考指示器与动效 Dock
   -------------------------------------------------------------------------- */
function initChatDock() {
  const input = document.getElementById("dockInput");
  const sendBtn = document.getElementById("dockSendBtn");
  const stream = document.getElementById("chatStream");
  const dockTags = document.querySelectorAll(".dock-tag");

  if (!input || !stream) return;

  function appendUserMessage(text) {
    const row = document.createElement("div");
    row.className = "chat-row animate-msg-enter";
    row.innerHTML = `
      <div class="user-msg-box">
        ${escapeHtml(text)}
      </div>
    `;
    stream.appendChild(row);
    scrollStreamSmooth();
  }

  function showTypingIndicator() {
    const row = document.createElement("div");
    row.className = "chat-row typing-row";
    row.id = "agentTypingRow";
    row.innerHTML = `
      <div class="typing-indicator-box">
        <div class="typing-dots">
          <span class="dot"></span>
          <span class="dot"></span>
          <span class="dot"></span>
        </div>
        <span class="typing-text">Agent 正在调取拓扑快照并进行沙箱预检...</span>
      </div>
    `;
    stream.appendChild(row);
    scrollStreamSmooth();
  }

  function removeTypingIndicator() {
    const row = document.getElementById("agentTypingRow");
    if (row) {
      row.style.transition = "opacity 200ms ease, transform 200ms ease";
      row.style.opacity = "0";
      row.style.transform = "translateY(-6px)";
      setTimeout(() => {
        if (row.parentNode) row.parentNode.removeChild(row);
      }, 200);
    }
  }

  function appendAgentReply(agentType, text, codeBlock = null) {
    const row = document.createElement("div");
    row.className = "chat-row animate-card-enter";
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
      <div class="agent-response-card">
        <div class="agent-card-header">
          <div class="agent-identity">
            <span class="warm-tag ${isNet ? 'warm-tag-teal' : 'warm-tag-golden'}">
              ${isNet ? '网络设备 Agent' : '服务器主机 Agent'}
            </span>
            <span class="warm-tag warm-tag-neutral">${isNet ? 'SW-CORE-01 (cisco_ios)' : 'SRV-APP-PROD-01 (linux)'}</span>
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
    scrollStreamSmooth();
  }

  function scrollStreamSmooth() {
    setTimeout(() => {
      stream.scrollTo({
        top: stream.scrollHeight,
        behavior: "smooth"
      });
    }, 50);
  }

  function handleSend() {
    const val = input.value.trim();
    if (!val) return;

    appendUserMessage(val);
    input.value = "";

    // 展现思考中脉冲指示器
    setTimeout(() => {
      showTypingIndicator();
    }, 180);

    // 模拟 Agent 深度思考后流式生成
    setTimeout(() => {
      removeTypingIndicator();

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
      }, 220);
    }, 700);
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
      tag.style.transform = "scale(0.92)";
      setTimeout(() => { tag.style.transform = ""; }, 150);

      input.value = `执行 SW-CORE-01 的 ${tag.textContent.replace('@', '')} 诊断`;
      input.focus();
    });
  });
}

/* --------------------------------------------------------------------------
   3. 生产安全阻断门禁: 丝滑转化与流水线联动动画
   -------------------------------------------------------------------------- */
window.handleDecision = function (action) {
  const card = document.getElementById("inlineApprovalCard");
  const badge = document.querySelector(".badge-count");
  const topBadge = document.getElementById("btnTopApproval");
  const navAlert = document.getElementById("navRunsAlert");

  if (!card) return;

  // 1. 按钮点击即时触发展开与加载态
  const clickedBtn = action === "approve" ? card.querySelector(".btn-approve") : card.querySelector(".btn-reject");
  const otherBtn = action === "approve" ? card.querySelector(".btn-reject") : card.querySelector(".btn-approve");

  if (clickedBtn) {
    clickedBtn.classList.add("btn-loading");
    clickedBtn.innerHTML = action === "approve" 
      ? `<span class="spin-ring"></span> 正在核准...` 
      : `<span class="spin-ring"></span> 正在阻断...`;
  }
  if (otherBtn) {
    otherBtn.style.opacity = "0.3";
    otherBtn.style.pointerEvents = "none";
  }

  // 2. 丝滑淡出原有内容与外框渐进形变 (Morphing)
  setTimeout(() => {
    card.classList.add("is-morphing");

    setTimeout(() => {
      if (action === "approve") {
        card.className = "approval-decision-bar decision-approved animate-decision-pop";
        card.innerHTML = `
          <div class="decision-feedback-content">
            <div class="decision-icon-wrap icon-success">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                <polyline points="22 4 12 14.01 9 11.01"></polyline>
              </svg>
            </div>
            <div class="decision-text-group">
              <div class="decision-feedback-title">✓ 生产安全门禁已核准放行</div>
              <div class="decision-feedback-desc">
                已向 Temporal 注入决策信号 <code>Signal: approval_decision -> APPROVED</code>，长任务工作流恢复调度执行，状态已同步至左侧导航执行流。
              </div>
            </div>
          </div>
        `;

        // 联动执行流页面中的流水线状态
        syncWorkflowApproved();
      } else {
        card.className = "approval-decision-bar decision-rejected animate-decision-pop";
        card.innerHTML = `
          <div class="decision-feedback-content">
            <div class="decision-icon-wrap icon-danger">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="15" y1="9" x2="9" y2="15"></line>
                <line x1="9" y1="9" x2="15" y2="15"></line>
              </svg>
            </div>
            <div class="decision-text-group">
              <div class="decision-feedback-title">✕ 生产安全门禁已驳回操作</div>
              <div class="decision-feedback-desc">
                已终止该指令的下发，审计日志已记录 REJECTED 阻断动作，避免生产路由漂移。
              </div>
            </div>
          </div>
        `;
      }

      // 3. 侧边栏待审批角标丝滑消除动画
      if (badge) {
        badge.classList.add("badge-pop-out");
        setTimeout(() => {
          badge.textContent = "0";
          badge.style.display = "none";
        }, 300);
      }
      if (navAlert) {
        navAlert.classList.add("badge-pop-out");
        setTimeout(() => {
          navAlert.textContent = "0";
          navAlert.style.display = "none";
        }, 300);
      }
      if (topBadge) {
        topBadge.style.transition = "all 400ms ease";
        topBadge.style.opacity = "0.45";
        topBadge.style.cursor = "default";
      }
    }, 280);
  }, 220);
};

/* --------------------------------------------------------------------------
   联动工作流执行流中的节点状态转换
   -------------------------------------------------------------------------- */
function syncWorkflowApproved() {
  const stepNodes = document.querySelectorAll(".step-node");
  const connectors = document.querySelectorAll(".step-connector");
  
  // 节点 3: "人工审批挂起" -> "审批已核准 (Pass)"
  if (stepNodes.length >= 4) {
    const approvalNode = stepNodes[2];
    approvalNode.classList.remove("active");
    approvalNode.classList.add("completed", "step-just-completed");
    
    const nodeDot = approvalNode.querySelector(".node-dot");
    if (nodeDot) nodeDot.innerHTML = "✓";
    
    const nodeLabel = approvalNode.querySelector(".node-label");
    if (nodeLabel) {
      nodeLabel.textContent = "审批已核准 (Pass)";
      nodeLabel.style.color = "var(--teal-primary)";
    }
    
    // 连接线流转点亮
    if (connectors.length >= 3) {
      connectors[2].classList.add("completed", "connector-fill-anim");
    }
    
    // 激活下一个节点 4: "设备适配下发"
    setTimeout(() => {
      const dispatchNode = stepNodes[3];
      dispatchNode.classList.add("active", "step-pulse-anim");
    }, 450);
  }
}

/* --------------------------------------------------------------------------
   4. 手动终端 (Web-PTY) 回退控制台 (带丝滑输出与打字流)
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
      p.className = "terminal-line-reveal";
      p.innerHTML = `<span style="color:var(--teal-primary); font-weight:700;">admin@sw-core-01#</span> ${escapeHtml(cmd)}`;
      body.appendChild(p);

      input.value = "";
      body.scrollTop = body.scrollHeight;

      // 模拟毫秒级回显，附带平滑 Reveal 动效
      setTimeout(() => {
        const res = document.createElement("div");
        res.className = "terminal-line-reveal";
        res.style.color = "var(--text-body)";
        res.style.marginBottom = "10px";

        if (cmd === "ls" || cmd.startsWith("show")) {
          res.innerHTML = `GigabitEthernet0/0 is up, line protocol is up (connected)<br>Hardware is Gigabit Ethernet, address is 0050.56a1.2b3c`;
        } else {
          res.innerHTML = `[Pty dispatch completed with exit_code: 0, duration: 8.4ms]`;
        }

        body.appendChild(res);
        body.scrollTo({
          top: body.scrollHeight,
          behavior: "smooth"
        });
      }, 120);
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
