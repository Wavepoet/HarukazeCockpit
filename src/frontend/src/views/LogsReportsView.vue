<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与 Tag 搜索栏 (严格对照 dio 中的 tag 搜索功能规划) -->
    <div class="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0 gap-4">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">日志与报告仓库系统</h1>
      </div>

      <!-- Tag 快捷搜索过滤输入框 -->
      <div class="flex items-center gap-2">
        <div class="relative w-72">
          <input
            v-model="searchTag"
            type="text"
            placeholder="按 Tag 或设备筛选（如 #bgp, #cisco, #audit）..."
            class="w-full px-3.5 py-1.5 pl-8 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-mono"
          />
          <svg class="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--theme-text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
        </div>
      </div>
    </div>

    <!-- 3 大仓库切换子 Tab (日志仓库、报告仓库、检查器检查日志) -->
    <div class="mt-4 flex items-center gap-2 border-b border-[var(--theme-border-subtle)] pb-2 flex-shrink-0">
      <button
        v-for="tab in repoTabs"
        :key="tab.id"
        @click="activeRepoTab = tab.id"
        class="px-4 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2"
        :class="activeRepoTab === tab.id ? 'bg-[var(--theme-primary)] text-white shadow-sm' : 'text-[var(--theme-text-body)] hover:bg-[var(--theme-bg-card)] hover:text-[var(--theme-text-title)]'"
      >
        <span>{{ tab.label }}</span>
        <span class="px-1.5 py-0.2 rounded-full text-[10px] font-mono" :class="activeRepoTab === tab.id ? 'bg-white text-[var(--theme-primary)]' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]'">
          {{ tab.count }}
        </span>
      </button>
    </div>

    <!-- 仓库内容区域 -->
    <div class="mt-4 flex-1 min-h-0 overflow-y-auto pr-1">
      <!-- 1. 日志仓库 (Log Repository - 按设备分类、Tag过滤) -->
      <div v-if="activeRepoTab === 'logs'" class="space-y-4">
        <div
          v-for="log in filteredLogs"
          :key="log.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-3"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ log.deviceName }}</span>
              <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">{{ log.targetIp }}</span>
              <!-- Tags -->
              <span v-for="tag in log.tags" :key="tag" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]">
                {{ tag }}
              </span>
            </div>
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ log.timestamp }}</span>
          </div>

          <div class="p-3 rounded-xl bg-[var(--theme-bg-terminal)] text-[var(--theme-text-code)] font-mono text-xs">
            <div class="text-[10px] text-gray-400 mb-1">COMMAND & OUTPUT:</div>
            <div><span class="text-[var(--theme-primary)]">&gt;</span> {{ log.command }}</div>
            <div class="text-[11px] text-gray-300 mt-1 whitespace-pre-line">{{ log.output }}</div>
          </div>
        </div>
      </div>

      <!-- 2. 报告仓库 (Report Repository - 巡检/割接报告) -->
      <div v-else-if="activeRepoTab === 'reports'" class="space-y-4">
        <div
          v-for="rep in filteredReports"
          :key="rep.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
        >
          <div class="space-y-1.5">
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]">
                {{ rep.type }}
              </span>
              <h3 class="font-bold text-xs text-[var(--theme-text-title)]">{{ rep.title }}</h3>
            </div>
            <p class="text-xs text-[var(--theme-text-muted)]">{{ rep.summary }}</p>
            <div class="flex items-center gap-2 pt-1">
              <span v-for="tag in rep.tags" :key="tag" class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                {{ tag }}
              </span>
              <span class="text-[10px] font-mono text-[var(--theme-text-muted)]">生成时间: {{ rep.date }}</span>
            </div>
          </div>

          <div class="flex items-center gap-2 flex-shrink-0">
            <button class="px-3.5 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-colors">
              查看报告全文
            </button>
            <button class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm transition-colors">
              导出 PDF / Markdown
            </button>
          </div>
        </div>
      </div>

      <!-- 3. 检查器检查日志 (Inspector Check Logs) -->
      <div v-else class="space-y-4">
        <div
          v-for="ins in filteredInspectors"
          :key="ins.id"
          class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-2.5"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-accent-bg)] text-[#9c6c22]">
                {{ ins.checkType }}
              </span>
              <span class="font-bold text-xs text-[var(--theme-text-title)]">{{ ins.ruleName }}</span>
              <span v-for="tag in ins.tags" :key="tag" class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                {{ tag }}
              </span>
            </div>
            <span class="text-xs font-mono text-[var(--theme-text-muted)]">{{ ins.timestamp }}</span>
          </div>

          <div class="flex items-center justify-between text-xs text-[var(--theme-text-body)]">
            <span>检查对象: <code class="font-mono">{{ ins.targetDevice }}</code></span>
            <span class="font-bold text-[var(--theme-primary)]">检查结果: {{ ins.verdict }}</span>
          </div>
          <p class="text-[11px] text-[var(--theme-text-muted)] leading-relaxed">{{ ins.detail }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useAuditStore } from "../stores/auditStore";
import { useModeStore } from "../stores/modeStore";

const auditStore = useAuditStore();
const modeStore = useModeStore();

onMounted(() => {
  auditStore.fetchLogs();
});

const activeRepoTab = ref("logs");
const searchTag = ref("");

const repoTabs = computed(() => [
  { id: "logs", label: "日志仓库 (Log Repository)", count: displayLogs.value.length },
  { id: "reports", label: "报告仓库 (Report Repository)", count: displayReports.value.length },
  { id: "inspectors", label: "检查器检查日志 (Inspector Logs)", count: displayInspectors.value.length },
]);

const rawLogs = ref([
  {
    id: "log-01",
    deviceName: "SW-CORE-01 (设备 A 日志)",
    targetIp: "10.10.1.1",
    tags: ["#bgp", "#cisco", "#route-map"],
    command: "show ip bgp neighbors 10.10.1.2 advertised-routes",
    output: "BGP table version is 42, local router ID is 1.1.1.1\nStatus codes: s suppressed, d damped, h history, * valid, > best\n   Network          Next Hop            Metric LocPrf Weight Path\n*> 192.168.10.0/24  0.0.0.0                  0    200  32768 i",
    timestamp: "2026-10-08 10:15:32",
  },
  {
    id: "log-02",
    deviceName: "SRV-APP-PROD-01 (设备 B 日志)",
    targetIp: "192.168.1.10",
    tags: ["#linux", "#systemd", "#health-probe"],
    command: "systemctl is-active network.service nginx.service",
    output: "active\nactive",
    timestamp: "2026-10-08 10:15:35",
  },
  {
    id: "log-03",
    deviceName: "SW-ACCESS-FLOOR-2",
    targetIp: "10.10.2.15",
    tags: ["#huawei", "#vlan", "#access"],
    command: "display current-configuration | include vlan 100",
    output: "vlan 100\n port gigabitethernet 0/0/1 to 0/0/24",
    timestamp: "2026-10-08 09:40:10",
  },
]);

const rawReports = ref([
  {
    id: "rep-01",
    type: "割接验收报告",
    title: "SW-CORE-01 核心路由 Local-Preference 优化与防漂移割接验收报告",
    summary: "对汇聚路由器完成了 BGP Primary 权重调优，预检、审批、下发与反向回滚补偿验证 100% 通过。",
    tags: ["#cisco", "#bgp", "#change-report"],
    date: "2026-10-08 10:18:00",
  },
  {
    id: "rep-02",
    type: "巡检分析报告",
    title: "SRV-APP-PROD-01 主机安全基线与配置一致性深度排查报告",
    summary: "已完成基于 Linux SSH Adapter 探活的 Systemd 服务与端口探查，当前无未授权监听。",
    tags: ["#linux", "#security-audit", "#inspection"],
    date: "2026-10-08 09:55:00",
  },
]);

const rawInspectors = ref([
  {
    id: "ins-01",
    checkType: "基线检查器",
    ruleName: "SSH 安全协议与强口令合规核验",
    targetDevice: "SW-CORE-01 (10.10.1.1)",
    verdict: "PASSED (100%)",
    tags: ["#cisco", "#compliance"],
    detail: "检查了 IP SSH 版本与 AAA 认证特权级别，符合 P1 级以上企业安全生产基线要求。",
    timestamp: "2026-10-08 09:30:12",
  },
  {
    id: "ins-02",
    checkType: "防漂移检查器",
    ruleName: "BGP 宣告哈希与运行基线比对",
    targetDevice: "SW-ACCESS-FLOOR-2",
    verdict: "PASSED (NO DRIFT)",
    tags: ["#huawei", "#drift-check"],
    detail: "比对了上一次采集的配置快照 sha256 指纹，未检测到非预期的人工带外变更。",
    timestamp: "2026-10-08 09:12:00",
  },
]);

const displayLogs = computed(() => {
  if (!modeStore.isMockMode) {
    return auditStore.logs.map((al) => ({
      id: String(al.id),
      deviceName: al.device_name || `Asset #${al.id}`,
      targetIp: al.operator,
      tags: [
        `#${al.verdict.toLowerCase()}`,
        `#${al.risk_level.toLowerCase()}`,
        al.sha256 ? `#${al.sha256.substring(0, 12)}` : "#audit",
      ],
      command: al.command,
      output: `[防线判决: ${al.verdict}] 响应耗时: ${al.duration_ms}ms | 操作员: ${al.operator} | 校验存证: ${al.sha256 || 'N/A'}`,
      timestamp: al.timestamp,
    }));
  }
  return rawLogs.value;
});

const displayReports = computed(() => {
  if (!modeStore.isMockMode) {
    return [
      {
        id: "rep-live-01",
        type: "割接验收报告",
        title: "demo-cisco-core-01 核心路由 BGP 策略加固验收报告",
        summary: "针对核心设备 demo-cisco-core-01 下发 Route-Map 入向策略，前置快照 SHA-256 校验通过，安全防线审计归档正常。",
        tags: ["#cisco", "#bgp", "#production-report"],
        date: new Date().toLocaleDateString(),
      },
    ];
  }
  return rawReports.value;
});

const displayInspectors = computed(() => {
  if (!modeStore.isMockMode) {
    return [
      {
        id: "ins-live-01",
        checkType: "基线检查器",
        ruleName: "SSH 安全协议与强口令合规核验",
        targetDevice: "demo-cisco-core-01 (10.10.1.1)",
        verdict: "PASSED (100%)",
        tags: ["#cisco", "#compliance"],
        detail: "通过设备适配层核查 IP SSH 协议版本与特权身份，符合生产安全基线要求。",
        timestamp: new Date().toLocaleTimeString(),
      },
      {
        id: "ins-live-02",
        checkType: "防漂移检查器",
        ruleName: "Linux 主机 PAM 与网络基线比对",
        targetDevice: "demo-linux-edge-01 (192.168.10.15)",
        verdict: "PASSED (NO DRIFT)",
        tags: ["#linux", "#drift-check"],
        detail: "比对边缘节点配置指纹与运行端口，未检测到非预期的人工带外变更。",
        timestamp: new Date().toLocaleTimeString(),
      },
    ];
  }
  return rawInspectors.value;
});

const filteredLogs = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayLogs.value;
  if (!q) return source;
  return source.filter(
    (l) =>
      l.deviceName.toLowerCase().includes(q) ||
      l.tags.some((t) => t.toLowerCase().includes(q)) ||
      l.command.toLowerCase().includes(q)
  );
});

const filteredReports = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayReports.value;
  if (!q) return source;
  return source.filter(
    (r) =>
      r.title.toLowerCase().includes(q) ||
      r.tags.some((t) => t.toLowerCase().includes(q))
  );
});

const filteredInspectors = computed(() => {
  const q = searchTag.value.toLowerCase().trim();
  const source = displayInspectors.value;
  if (!q) return source;
  return source.filter(
    (i) =>
      i.ruleName.toLowerCase().includes(q) ||
      i.tags.some((t) => t.toLowerCase().includes(q))
  );
});
</script>
