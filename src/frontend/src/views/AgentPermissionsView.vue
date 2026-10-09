<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">Agent 权限设置中心</h1>
      </div>

      <span class="px-3 py-1 rounded-full text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
        零信任多 Agent 权限隔离
      </span>
    </div>

    <div class="mt-6 space-y-6 flex-1 min-h-0">
      <!-- 1. Agent 身份定义表 (Agent Identities) -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <h2 class="text-sm font-bold text-[var(--theme-text-title)]">Agent 身份与角色定义 (Agent Identities)</h2>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-start gap-3">
            <div class="w-9 h-9 rounded-xl bg-[var(--theme-primary-bg)] border border-[var(--theme-primary-border)] flex items-center justify-center font-bold text-xs text-[var(--theme-primary)] flex-shrink-0">
              NET
            </div>
            <div class="space-y-1 text-xs">
              <div class="flex items-center gap-2">
                <span class="font-bold text-[var(--theme-text-title)]">网络设备 Agent (Network Agent)</span>
                <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold">核心专家</span>
              </div>
              <p class="text-[var(--theme-text-muted)] leading-relaxed">
                专职 Cisco IOS、Huawei VRP 与 Arista 等网络设备。拥有特权模式（Enable）与交互式路由巡检权限。
              </p>
            </div>
          </div>

          <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-start gap-3">
            <div class="w-9 h-9 rounded-xl bg-[var(--theme-accent-bg)] border border-[var(--theme-accent-border)] flex items-center justify-center font-bold text-xs text-[#9c6c22] flex-shrink-0">
              SRV
            </div>
            <div class="space-y-1 text-xs">
              <div class="flex items-center gap-2">
                <span class="font-bold text-[var(--theme-text-title)]">服务器主机 Agent (Host Agent)</span>
                <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-accent-bg)] text-[#9c6c22] font-bold">主机专家</span>
              </div>
              <p class="text-[var(--theme-text-muted)] leading-relaxed">
                专职 Linux 主机与微容器服务沙箱。拥有系统服务管理与诊断权限，严格受限 sudo 提权白名单。
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- 2. Agent - 资产特权授权矩阵 (Authorization Matrix) -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <div class="border-b border-[var(--theme-border)] pb-3">
          <h2 class="text-sm font-bold text-[var(--theme-text-title)]">Agent 设备操作权限矩阵 (Which Agent can do what on which device)</h2>
          <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
            严格界定哪些 Agent 拥有对特定资产的只读诊断、配置修改或高危提权能力
          </p>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">已连接受管设备</th>
                <th class="py-3 px-3">平台类别</th>
                <th class="py-3 px-3">网络设备 Agent 权限</th>
                <th class="py-3 px-3">服务器主机 Agent 权限</th>
                <th class="py-3 px-3">安全审计专员权限</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr v-for="item in permissionMatrix" :key="item.deviceId" class="hover:bg-[var(--theme-border-subtle)]/40 transition-colors">
                <td class="py-3.5 px-3">
                  <div class="font-bold text-[var(--theme-text-title)]">{{ item.deviceName }}</div>
                  <div class="text-[10px] text-[var(--theme-text-muted)] font-mono">{{ item.ip }}</div>
                </td>
                <td class="py-3.5 px-3">
                  <span class="warm-tag warm-tag-neutral">{{ item.platform }}</span>
                </td>
                <td class="py-3.5 px-3">
                  <select v-model="item.netAgentPerm" class="px-2.5 py-1 rounded-lg bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-semibold">
                    <option value="FULL_CONFIG">完全配置变更 (需审批)</option>
                    <option value="READ_ONLY">只读诊断 (免审批)</option>
                    <option value="FORBIDDEN">禁止访问</option>
                  </select>
                </td>
                <td class="py-3.5 px-3">
                  <select v-model="item.srvAgentPerm" class="px-2.5 py-1 rounded-lg bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-semibold">
                    <option value="FULL_SUDO">特权 Sudo 管理 (需审批)</option>
                    <option value="READ_ONLY">只读巡检 (免审批)</option>
                    <option value="FORBIDDEN">禁止访问</option>
                  </select>
                </td>
                <td class="py-3.5 px-3">
                  <span class="inline-flex items-center gap-1 text-[11px] font-bold text-[var(--theme-primary)]">
                    <span>只读审计</span>
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useModeStore } from "../stores/modeStore";

const deviceStore = useDeviceStore();
const modeStore = useModeStore();

interface MatrixItem {
  deviceId: string;
  deviceName: string;
  platform: string;
  ip: string;
  netAgentPerm: string;
  srvAgentPerm: string;
}

const permissionMatrix = ref<MatrixItem[]>([]);

function syncMatrix() {
  if (deviceStore.devices.length === 0) {
    if (modeStore.isMockMode) {
      permissionMatrix.value = [
        {
          deviceId: "dev-01",
          deviceName: "SW-CORE-01",
          platform: "cisco_ios",
          ip: "10.10.1.1:22",
          netAgentPerm: "FULL_CONFIG",
          srvAgentPerm: "FORBIDDEN",
        },
        {
          deviceId: "dev-02",
          deviceName: "SRV-APP-PROD-01",
          platform: "linux",
          ip: "192.168.1.10:22",
          netAgentPerm: "FORBIDDEN",
          srvAgentPerm: "FULL_SUDO",
        },
      ];
    } else {
      permissionMatrix.value = [];
    }
    return;
  }

  permissionMatrix.value = deviceStore.devices.map((d) => {
    const isNet = ["cisco_ios", "huawei_vrp", "arista_eos"].includes(d.device_type);
    return {
      deviceId: d.id,
      deviceName: d.name,
      platform: d.device_type,
      ip: `${d.host || "10.10.1.1"}:${d.port || 22}`,
      netAgentPerm: isNet ? "FULL_CONFIG" : "FORBIDDEN",
      srvAgentPerm: isNet ? "FORBIDDEN" : "FULL_SUDO",
    };
  });
}

onMounted(async () => {
  if (deviceStore.devices.length === 0) {
    await deviceStore.fetchDevices();
  }
  syncMatrix();
});

watch(() => deviceStore.devices, syncMatrix, { deep: true });
watch(() => modeStore.isMockMode, syncMatrix);
</script>
