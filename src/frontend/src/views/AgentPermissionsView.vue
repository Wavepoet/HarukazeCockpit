<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('perms.title') }}</h1>
      </div>

      <span class="px-3 py-1 rounded-full text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
        {{ t('perms.zeroTrust') }}
      </span>
    </div>

    <div class="mt-6 space-y-6 flex-1 min-h-0">
      <!-- 1. Agent 身份定义表 (Agent Identities) -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('perms.identitiesTitle') }}</h2>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-start gap-3">
            <div class="w-9 h-9 rounded-xl bg-[var(--theme-primary-bg)] border border-[var(--theme-primary-border)] flex items-center justify-center font-bold text-xs text-[var(--theme-primary)] flex-shrink-0">
              NET
            </div>
            <div class="space-y-1 text-xs">
              <div class="flex items-center gap-2">
                <span class="font-bold text-[var(--theme-text-title)]">{{ t('perms.netAgent') }}</span>
                <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold">{{ t('perms.coreExpert') }}</span>
              </div>
              <p class="text-[var(--theme-text-muted)] leading-relaxed">
                {{ t('perms.netAgentDesc') }}
              </p>
            </div>
          </div>

          <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-start gap-3">
            <div class="w-9 h-9 rounded-xl bg-[var(--theme-accent-bg)] border border-[var(--theme-accent-border)] flex items-center justify-center font-bold text-xs text-[#9c6c22] flex-shrink-0">
              SRV
            </div>
            <div class="space-y-1 text-xs">
              <div class="flex items-center gap-2">
                <span class="font-bold text-[var(--theme-text-title)]">{{ t('perms.srvAgent') }}</span>
                <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-accent-bg)] text-[#9c6c22] font-bold">{{ t('perms.hostExpert') }}</span>
              </div>
              <p class="text-[var(--theme-text-muted)] leading-relaxed">
                {{ t('perms.srvAgentDesc') }}
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- 2. Agent - 资产特权授权矩阵 (Authorization Matrix) -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <div class="border-b border-[var(--theme-border)] pb-3">
          <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('perms.matrixTitle') }}</h2>
          <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
            {{ t('perms.matrixDesc') }}
          </p>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">{{ t('perms.thDevice') }}</th>
                <th class="py-3 px-3">{{ t('perms.thPlatform') }}</th>
                <th class="py-3 px-3">{{ t('perms.thNetPerm') }}</th>
                <th class="py-3 px-3">{{ t('perms.thSrvPerm') }}</th>
                <th class="py-3 px-3">{{ t('perms.thAuditPerm') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr v-if="permissionMatrix.length === 0">
                <td colspan="5" class="py-8 text-center text-xs text-[var(--theme-text-muted)]">
                  {{ t('perms.emptyDesc') }}
                </td>
              </tr>
              <tr v-else v-for="item in permissionMatrix" :key="item.deviceId" class="hover:bg-[var(--theme-border-subtle)]/40 transition-colors">
                <td class="py-3.5 px-3">
                  <div class="font-bold text-[var(--theme-text-title)]">{{ item.deviceName }}</div>
                  <div class="text-[10px] text-[var(--theme-text-muted)] font-mono">{{ item.ip }}</div>
                </td>
                <td class="py-3.5 px-3">
                  <span class="warm-tag warm-tag-neutral">{{ item.platform }}</span>
                </td>
                <td class="py-3.5 px-3">
                  <select v-model="item.netAgentPerm" class="px-2.5 py-1 rounded-lg bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-semibold">
                    <option value="FULL_CONFIG">{{ t('perms.optFullConfig') }}</option>
                    <option value="READ_ONLY">{{ t('perms.optReadOnlyDiag') }}</option>
                    <option value="FORBIDDEN">{{ t('perms.optForbidden') }}</option>
                  </select>
                </td>
                <td class="py-3.5 px-3">
                  <select v-model="item.srvAgentPerm" class="px-2.5 py-1 rounded-lg bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-semibold">
                    <option value="FULL_SUDO">{{ t('perms.optFullSudo') }}</option>
                    <option value="READ_ONLY">{{ t('perms.optReadOnlyInspect') }}</option>
                    <option value="FORBIDDEN">{{ t('perms.optForbidden') }}</option>
                  </select>
                </td>
                <td class="py-3.5 px-3">
                  <span class="inline-flex items-center gap-1 text-[11px] font-bold text-[var(--theme-primary)]">
                    <span>{{ t('perms.optReadOnlyAudit') }}</span>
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
import { useI18n } from "../i18n";

const deviceStore = useDeviceStore();
const { t } = useI18n();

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
    permissionMatrix.value = [];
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
</script>
