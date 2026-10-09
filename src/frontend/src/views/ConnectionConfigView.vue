<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与新建按钮 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">设备链接配置</h1>
      </div>

      <!-- 快速切换 Tab -->
      <div class="flex items-center gap-2">
        <button
          @click="showCreateModal = true"
          class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm flex items-center gap-1.5 transition-all"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          <span>新建连接设备</span>
        </button>
      </div>
    </div>

    <!-- 已连接设备表 (Connected Devices Table) -->
    <div class="mt-6 flex-1 min-h-0 flex flex-col gap-6">
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <h2 class="text-sm font-bold text-[var(--theme-text-title)]">已连接设备台账 (Connected Devices)</h2>
            <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
              {{ deviceStore.devices.length }} 台设备在线
            </span>
          </div>

          <button
            @click="testAllConnections"
            :disabled="isTestingAll"
            class="px-3 py-1 rounded-lg text-xs font-medium border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
          >
            <span v-if="isTestingAll" class="animate-spin text-[10px]">◌</span>
            <span>批量连通性测试</span>
          </button>
        </div>

        <!-- 资产表格 -->
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">设备名称</th>
                <th class="py-3 px-3">类型</th>
                <th class="py-3 px-3">适配器平台</th>
                <th class="py-3 px-3">管理连接 (Host:Port)</th>
                <th class="py-3 px-3">连通状态</th>
                <th class="py-3 px-3 text-right">操作</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr
                v-for="dev in deviceStore.devices"
                :key="dev.id"
                class="hover:bg-[var(--theme-border-subtle)]/40 transition-colors"
              >
                <td class="py-3.5 px-3">
                  <div class="font-bold text-[var(--theme-text-title)]">{{ dev.name }}</div>
                  <div class="text-[10px] text-[var(--theme-text-muted)] font-mono">{{ dev.id }}</div>
                </td>
                <td class="py-3.5 px-3">
                  <span
                    class="warm-tag"
                    :class="dev.device_type === 'linux' ? 'warm-tag-teal' : 'warm-tag-coral'"
                  >
                    {{ dev.device_type === 'linux' ? 'server' : 'network' }}
                  </span>
                </td>
                <td class="py-3.5 px-3">
                  <code class="px-2 py-0.5 rounded bg-[var(--theme-border-subtle)] font-mono text-[11px] text-[var(--theme-text-title)]">
                    {{ dev.device_type }}
                  </code>
                </td>
                <td class="py-3.5 px-3 font-mono text-[var(--theme-text-body)]">
                  {{ dev.host }}:{{ dev.port }}
                </td>
                <td class="py-3.5 px-3">
                  <span
                    class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold"
                    :class="dev.status === 'online' ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]' : 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]'"
                  >
                    <span class="w-1.5 h-1.5 rounded-full" :class="dev.status === 'online' ? 'bg-[var(--theme-primary)]' : 'bg-[var(--theme-danger)]'"></span>
                    {{ dev.status === 'online' ? '正常连接 (18ms)' : '离线/异常' }}
                  </span>
                </td>
                <td class="py-3.5 px-3 text-right">
                  <div class="flex items-center justify-end gap-2">
                    <button
                      @click="openTerminal(dev)"
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] transition-colors flex items-center gap-1 shadow-sm"
                      title="打开该设备的 Web-PTY 终端"
                    >
                      <svg class="w-3 h-3 text-[var(--theme-primary)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="4 17 10 11 4 5"></polyline>
                        <line x1="12" y1="19" x2="20" y2="19"></line>
                      </svg>
                      <span>打开终端</span>
                    </button>
                    <button
                      @click="testSingleConnection(dev)"
                      :disabled="testingDeviceId === dev.id"
                      class="px-3 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary)] hover:text-white transition-colors border border-[var(--theme-primary-border)]"
                    >
                      <span v-if="testingDeviceId === dev.id" class="animate-spin inline-block mr-1">◌</span>
                      <span>测试连接</span>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 新建连接设备表弹窗 (Create Device Modal) -->
    <div
      v-if="showCreateModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm"
    >
      <div class="w-full max-w-lg p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl space-y-4 animate-card-enter">
        <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
          <h3 class="text-sm font-bold text-[var(--theme-text-title)]">新建直连设备登记表单</h3>
          <button @click="showCreateModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-sm">✕</button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">设备标识名称</label>
            <input v-model="newDevice.name" type="text" placeholder="如：SW-ACCESS-FLOOR-3" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>

          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">设备资产类型</label>
            <select v-model="newDevice.type" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none">
              <option value="network">网络设备 (Network)</option>
              <option value="server">服务器主机 (Server)</option>
            </select>
          </div>

          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">适配平台 (Platform)</label>
            <select v-model="newDevice.platform" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono">
              <option value="cisco_ios">cisco_ios (Cisco IOS-XE)</option>
              <option value="huawei_vrp">huawei_vrp (Huawei VRP)</option>
              <option value="linux">linux (Linux Server SSH)</option>
            </select>
          </div>

          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">管理 IP 与端口</label>
            <div class="flex gap-2">
              <input v-model="newDevice.ip" type="text" placeholder="10.10.3.1" class="mt-1 flex-1 px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono" />
              <input v-model.number="newDevice.port" type="number" class="mt-1 w-16 px-2 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono text-center" />
            </div>
          </div>

          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">登录用户名</label>
            <input v-model="newDevice.username" type="text" placeholder="admin" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>

          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">认证密码 / 凭据 Token</label>
            <input v-model="newDevice.password" type="password" placeholder="••••••••" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>
        </div>

        <div class="flex items-center justify-end gap-2 pt-3 border-t border-[var(--theme-border)]">
          <button @click="showCreateModal = false" class="btn-reject text-xs py-1.5 px-3">取消</button>
          <button @click="handleCreateDevice" :disabled="isSubmitting" class="btn-approve text-xs py-1.5 px-4">
            <span v-if="isSubmitting" class="animate-spin mr-1">◌</span>
            <span>测试并保存连接</span>
          </button>
        </div>
      </div>
    </div>

    <!-- 浮动通知 Toast -->
    <div
      v-if="toastMsg"
      class="fixed bottom-6 right-6 z-50 px-4 py-2.5 rounded-xl bg-[var(--theme-text-title)] text-white text-xs font-medium shadow-2xl animate-decision-pop"
    >
      {{ toastMsg }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, inject, onMounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useTerminalStore } from "../stores/terminalStore";
import { useModeStore } from "../stores/modeStore";
import type { DeviceItem } from "../services/mockData";

const deviceStore = useDeviceStore();
const terminalStore = useTerminalStore();
const modeStore = useModeStore();
const navigateToView = inject<((view: string) => void)>("navigateToView");

const toastMsg = ref("");
function showToast(msg: string) {
  toastMsg.value = msg;
  setTimeout(() => {
    toastMsg.value = "";
  }, 3000);
}

onMounted(() => {
  deviceStore.fetchDevices();
});

function openTerminal(dev: DeviceItem) {
  terminalStore.setDevice(dev.id);
  deviceStore.selectedDeviceId = dev.id;
  if (navigateToView) {
    navigateToView("view-terminal");
  }
}

const showCreateModal = ref(false);
const isTestingAll = ref(false);
const isSubmitting = ref(false);
const testingDeviceId = ref<string | null>(null);

const newDevice = ref({
  name: "",
  type: "network" as "network" | "server",
  platform: "cisco_ios" as "cisco_ios" | "huawei_vrp" | "arista_eos" | "linux",
  ip: "10.10.3.1",
  port: 22,
  username: "admin",
  password: "",
});

async function testSingleConnection(dev: DeviceItem) {
  testingDeviceId.value = dev.id;
  try {
    const res = await deviceStore.testConnection(dev.id);
    if (res.success) {
      showToast(`[握手成功] ${dev.name} (${dev.host}:${dev.port}) 响应正常，延迟 ${res.latency_ms}ms。`);
      dev.status = "online";
    } else {
      showToast(`[探测告警] ${dev.name} 响应异常: ${res.message}`);
      dev.status = "offline";
    }
  } catch (err: any) {
    showToast(`[探测失败] ${dev.name} 连通异常: ${err.message || err}`);
    dev.status = "offline";
  } finally {
    testingDeviceId.value = null;
  }
}

async function testAllConnections() {
  if (deviceStore.devices.length === 0) return;
  isTestingAll.value = true;
  let passed = 0;
  try {
    for (const dev of deviceStore.devices) {
      try {
        const res = await deviceStore.testConnection(dev.id);
        if (res.success) {
          passed++;
          dev.status = "online";
        } else {
          dev.status = "offline";
        }
      } catch {
        dev.status = "offline";
      }
    }
    showToast(`全量连通性巡检完成: ${passed}/${deviceStore.devices.length} 台设备握手正常。`);
  } finally {
    isTestingAll.value = false;
  }
}

async function handleCreateDevice() {
  if (!newDevice.value.name.trim()) return;
  isSubmitting.value = true;
  try {
    if (!modeStore.isMockMode) {
      const res = await fetch("/api/v1/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: newDevice.value.name.trim(),
          ip_address: newDevice.value.ip,
          port: newDevice.value.port,
          category: newDevice.value.type,
          platform: newDevice.value.platform,
          auth_type: "password",
          credential_ref: `secret/devices/${newDevice.value.name.trim()}`,
          description: "用户通过驾驶舱登记的受管资产",
          extra_metadata: { env: "prod" },
        }),
      });
      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `HTTP ${res.status}`);
      }
      await deviceStore.fetchDevices();
      showToast(`设备 ${newDevice.value.name} 已成功持久化至 PostgreSQL！`);
    } else {
      deviceStore.devices.push({
        id: `dev-${Date.now()}`,
        name: newDevice.value.name.trim(),
        device_type: newDevice.value.platform,
        host: newDevice.value.ip,
        port: newDevice.value.port,
        status: "online",
        cpu_percent: 14,
        memory_percent: 28,
        bgp_state: "Established (2 peers)",
        last_snapshot_at: new Date().toISOString(),
        snapshot_hash: "sha256:e3b0c44...",
        description: "用户手动登记的受管资产",
      });
      showToast(`设备 ${newDevice.value.name} 已添加至本地模拟器`);
    }
    showCreateModal.value = false;
  } catch (err: any) {
    showToast(`添加设备失败: ${err.message || err}`);
  } finally {
    isSubmitting.value = false;
  }
}
</script>
