<template>
  <div class="h-full flex flex-col p-6 overflow-hidden">
    <!-- 顶部概览栏与操作区 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">安全策略与沙箱演练</h1>
        <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
          微秒级正则索引匹配池、DB 与 YAML 双向热重载同步及零副作用 Dry-Run 离线预演
        </p>
      </div>

      <!-- 同步按键组 -->
      <div class="flex items-center gap-2">
        <button
          @click="handleSync('yaml_to_db')"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-border-subtle)] hover:bg-[var(--theme-border)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
        >
          <span>YAML 导入至 DB</span>
        </button>
        <button
          @click="handleSync('db_to_yaml')"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] hover:text-white border border-[var(--theme-primary-border)] transition-all flex items-center gap-1.5"
        >
          <span>DB 导出为 YAML (GitOps)</span>
        </button>
      </div>
    </div>

    <!-- 主体区域：上方安全规则表 + 下方沙箱演练工作台 -->
    <div class="flex-1 grid grid-cols-12 gap-6 pt-4 overflow-hidden">
      <!-- 1. 左侧/上半部：安全规则全生命周期管理表 (7列) -->
      <div class="col-span-7 flex flex-col gap-3 overflow-hidden">
        <div class="flex items-center justify-between">
          <h3 class="font-bold text-xs text-[var(--theme-text-title)] uppercase tracking-wider">
            活动安全规则池 ({{ ruleStore.rules.length }})
          </h3>
          <div class="flex items-center gap-1.5 text-xs">
            <span class="text-[11px] text-[var(--theme-text-muted)]">分类:</span>
            <select
              v-model="filterType"
              class="px-2 py-1 rounded bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[11px] text-[var(--theme-text-title)] focus:outline-none"
            >
              <option value="all">全量规则</option>
              <option value="command">命令拦截 (Command)</option>
              <option value="code">代码静态 (Code)</option>
            </select>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)]">
          <table class="w-full text-left text-xs border-collapse">
            <thead class="sticky top-0 bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] text-[10px] uppercase font-mono border-b border-[var(--theme-border)]">
              <tr>
                <th class="py-2.5 px-3">规则 ID</th>
                <th class="py-2.5 px-2">动作</th>
                <th class="py-2.5 px-2">风险</th>
                <th class="py-2.5 px-3">匹配正则表达式</th>
                <th class="py-2.5 px-3">描述</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border)] font-mono text-[11px]">
              <tr
                v-for="r in filteredRules"
                :key="r.id"
                class="hover:bg-[var(--theme-border-subtle)] transition-colors"
              >
                <td class="py-2.5 px-3 font-bold text-[var(--theme-text-title)]">
                  {{ r.rule_id }}
                </td>
                <td class="py-2.5 px-2">
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-bold"
                    :class="getActionBadgeClass(r.action)"
                  >
                    {{ r.action }}
                  </span>
                </td>
                <td class="py-2.5 px-2">
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-bold"
                    :class="getRiskBadgeClass(r.risk_level)"
                  >
                    {{ r.risk_level }}
                  </span>
                </td>
                <td class="py-2.5 px-3 text-[var(--theme-text-muted)] truncate max-w-[160px]" :title="r.pattern">
                  {{ r.pattern }}
                </td>
                <td class="py-2.5 px-3 font-sans text-xs text-[var(--theme-text-body)] truncate max-w-[180px]" :title="r.description">
                  {{ r.description }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 2. 右侧/下半部：零副作用沙箱演练控制台 (5列) -->
      <div class="col-span-5 flex flex-col gap-3 overflow-hidden">
        <h3 class="font-bold text-xs text-[var(--theme-text-title)] uppercase tracking-wider flex items-center justify-between">
          <span>Dry-Run 仿真预演演练台</span>
          <span class="text-[10px] text-[var(--theme-text-muted)] font-normal">零副作用离线沙箱仲裁</span>
        </h3>

        <!-- 输入区域 -->
        <div class="p-4 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)] flex flex-col gap-3">
          <label class="text-[11px] text-[var(--theme-text-muted)]">
            输入拟下发的多行候选命令（每行一条）：
          </label>
          <textarea
            v-model="dryRunInput"
            rows="5"
            placeholder="show ip route&#10;rm -rf /var/log/app&#10;router bgp 65001"
            class="w-full p-3 rounded-xl bg-[var(--theme-bg-terminal)] text-[var(--theme-text-code)] font-mono text-xs focus:outline-none focus:ring-1 focus:ring-[var(--theme-primary)] resize-none"
          ></textarea>

          <div class="flex items-center justify-between">
            <span class="text-[10px] text-[var(--theme-text-muted)]">
              预置命令集: <a @click.prevent="loadPreset" class="underline cursor-pointer text-[var(--theme-primary)]">混合风险样本</a>
            </span>
            <button
              @click="handleDryRun"
              :disabled="ruleStore.loading"
              class="px-4 py-2 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm transition-all"
            >
              {{ ruleStore.loading ? "正在沙箱推演..." : "执行仿真演练" }}
            </button>
          </div>
        </div>

        <!-- 演练仲裁结果面板 -->
        <div
          v-if="ruleStore.dryRunResult"
          class="flex-1 p-4 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-[var(--theme-shadow-sm)] flex flex-col gap-3 overflow-y-auto animate-decision-pop"
        >
          <div class="flex items-center justify-between pb-2 border-b border-[var(--theme-border)]">
            <div class="flex items-center gap-2">
              <span class="text-xs font-bold text-[var(--theme-text-title)]">综合仲裁裁定:</span>
              <span
                class="px-2 py-0.5 rounded text-xs font-bold"
                :class="getActionBadgeClass(ruleStore.dryRunResult.overall_verdict)"
              >
                {{ ruleStore.dryRunResult.overall_verdict }}
              </span>
            </div>
            <span
              class="px-2 py-0.5 rounded text-[10px] font-bold"
              :class="getRiskBadgeClass(ruleStore.dryRunResult.highest_risk_level)"
            >
              最高风险: {{ ruleStore.dryRunResult.highest_risk_level }}
            </span>
          </div>

          <!-- 各命令仲裁细目 -->
          <div class="flex flex-col gap-2 font-mono text-xs">
            <div
              v-for="(item, idx) in ruleStore.dryRunResult.results"
              :key="idx"
              class="p-2.5 rounded-xl border flex items-center justify-between"
              :class="item.verdict === 'BLOCK' ? 'bg-red-50/50 border-red-200' : item.verdict === 'REQUIRE_APPROVAL' ? 'bg-amber-50/50 border-amber-200' : 'bg-gray-50/50 border-gray-200'"
            >
              <div class="flex flex-col truncate pr-2">
                <span class="font-bold text-[var(--theme-text-title)]">{{ item.command }}</span>
                <span v-if="item.matched_rule_id" class="text-[10px] text-[var(--theme-text-muted)] font-mono">
                  命中: {{ item.matched_rule_id }}
                </span>
              </div>
              <span
                class="px-2 py-0.5 rounded text-[10px] font-bold flex-shrink-0"
                :class="getActionBadgeClass(item.verdict)"
              >
                {{ item.verdict }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Toast 提示 -->
    <div
      v-if="toastMsg"
      class="fixed bottom-6 right-6 z-50 px-4 py-2.5 rounded-xl bg-[var(--theme-text-title)] text-white text-xs font-medium shadow-2xl animate-decision-pop"
    >
      {{ toastMsg }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRuleStore } from "../stores/ruleStore";
import type { SecurityRuleItem } from "../services/mockData";

const ruleStore = useRuleStore();
const filterType = ref("all");
const dryRunInput = ref("show ip route\nrouter bgp 65001\nrm -rf /var/log/temp");
const toastMsg = ref("");

function showToast(msg: string) {
  toastMsg.value = msg;
  setTimeout(() => {
    toastMsg.value = "";
  }, 2500);
}

const filteredRules = computed(() => {
  if (filterType.value === "all") return ruleStore.rules;
  return ruleStore.rules.filter((r: SecurityRuleItem) => r.rule_type === filterType.value);
});

function getActionBadgeClass(action: string) {
  if (action === "BLOCK") return "bg-red-100 text-red-700 border border-red-200";
  if (action === "REQUIRE_APPROVAL") return "bg-amber-100 text-amber-800 border border-amber-200";
  return "bg-emerald-100 text-emerald-700 border border-emerald-200";
}

function getRiskBadgeClass(risk: string) {
  if (risk === "CRITICAL") return "bg-red-600 text-white";
  if (risk === "HIGH") return "bg-amber-500 text-white";
  if (risk === "MEDIUM") return "bg-blue-500 text-white";
  return "bg-gray-200 text-gray-700";
}

async function handleSync(direction: "db_to_yaml" | "yaml_to_db") {
  const res = await ruleStore.syncRules(direction);
  showToast(res.message);
}

function loadPreset() {
  dryRunInput.value = "show interfaces status\nuptime\nneighbor 192.168.10.5 route-map RM_PROD_OUT out\nwrite erase";
}

async function handleDryRun() {
  const lines = dryRunInput.value
    .split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  if (lines.length === 0) return;
  await ruleStore.runDryRun(lines);
}

onMounted(() => {
  if (ruleStore.rules.length === 0) {
    ruleStore.fetchRules();
  }
});
</script>
