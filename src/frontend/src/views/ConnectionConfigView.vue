<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题与新建按钮 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('conn.title') }}</h1>
      </div>

      <!-- 快速切换 Tab / 新建按钮 -->
      <div class="flex items-center gap-2">
        <button
          @click="openCreateModal"
          class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm flex items-center gap-1.5 transition-all"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          <span>{{ t('conn.newDevice') }}</span>
        </button>
      </div>
    </div>

    <!-- 已连接设备表 (Connected Devices Table) -->
    <div class="mt-6 flex-1 min-h-0 flex flex-col gap-6">
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <!-- 标题行与批量测试 -->
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('conn.tableTitle') }}</h2>
            <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
              {{ t('conn.onlineDevices', { count: onlineDevicesCount }) }}
            </span>
          </div>

          <button
            @click="testAllConnections"
            :disabled="isTestingAll"
            class="px-3 py-1 rounded-lg text-xs font-medium border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
          >
            <span v-if="isTestingAll" class="animate-spin text-[10px]">◌</span>
            <span>{{ t('conn.batchTest') }}</span>
          </button>
        </div>

        <!-- 实时搜索与过滤栏 -->
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
          <!-- 实时模糊搜索框 (支持设备名、IP、标签、模板) -->
          <div class="relative flex-1 max-w-md">
            <span class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--theme-text-muted)]">
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="11" cy="11" r="8"></circle>
                <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
              </svg>
            </span>
            <input
              v-model="searchQuery"
              type="text"
              :placeholder="t('conn.searchPlaceholder')"
              class="w-full pl-9 pr-8 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] placeholder-[var(--theme-text-muted)] focus:outline-none focus:border-[var(--theme-primary)] transition-colors"
            />
            <button
              v-if="searchQuery"
              @click="searchQuery = ''"
              class="absolute inset-y-0 right-0 pr-2.5 flex items-center text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-xs"
              title="清空搜索"
            >
              ✕
            </button>
          </div>

          <!-- 筛选状态与清除按钮 -->
          <div class="flex items-center gap-2">
            <span v-if="selectedFilterTag || searchQuery" class="text-xs text-[var(--theme-text-muted)]">
              已筛选: <b class="text-[var(--theme-text-title)]">{{ filteredDevices.length }}</b> / {{ deviceStore.devices.length }}
            </span>
            <button
              v-if="selectedFilterTag || searchQuery"
              @click="clearFilters"
              class="px-2.5 py-1 rounded-lg text-xs font-medium text-[var(--theme-text-muted)] hover:text-[var(--theme-danger)] hover:bg-[var(--theme-danger-bg)] border border-[var(--theme-border)] transition-colors flex items-center gap-1"
            >
              <span>✕</span>
              <span>{{ t('conn.clearFilter') }}</span>
            </button>
          </div>
        </div>

        <!-- 标签 (Tags) 快速过滤胶囊与全局管理 -->
        <div class="flex items-center justify-between gap-2 flex-wrap pt-0.5 text-xs">
          <div class="flex items-center gap-1.5 flex-wrap">
            <span class="text-[var(--theme-text-muted)] text-[11px] font-medium mr-1">{{ t('conn.filterTag') }}:</span>
            <button
              @click="selectedFilterTag = null"
              class="px-2 py-0.5 rounded-lg text-[11px] font-medium transition-all"
              :class="selectedFilterTag === null ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-xs' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)] hover:bg-[var(--theme-border)]'"
            >
              {{ t('conn.filterAllTags') }}
            </button>
            <button
              v-for="tagItem in allUniqueTags"
              :key="tagItem.name"
              @click="toggleTagFilter(tagItem.name)"
              class="px-2 py-0.5 rounded-lg text-[11px] font-mono transition-all flex items-center gap-1 cursor-pointer"
              :class="selectedFilterTag === tagItem.name ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-xs' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)] hover:bg-[var(--theme-border)]'"
            >
              <span>#{{ tagItem.name }}</span>
              <span class="text-[9px] opacity-75">({{ tagItem.count }})</span>
            </button>
          </div>

          <button
            @click="openTagPoolModal"
            class="px-2.5 py-1 rounded-lg text-xs font-semibold border border-[var(--theme-border)] hover:border-[var(--theme-primary)] text-[var(--theme-text-title)] hover:text-[var(--theme-primary)] bg-[var(--theme-bg-card-secondary)] transition-all flex items-center gap-1.5 shadow-xs cursor-pointer ml-auto"
            :title="t('conn.tagPoolSubtitle')"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"></path>
              <line x1="7" y1="7" x2="7.01" y2="7"></line>
            </svg>
            <span>{{ t('conn.tagPoolBtn') }}</span>
          </button>
        </div>

        <!-- 资产表格 -->
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">{{ t('conn.thName') }}</th>
                <th class="py-3 px-3">{{ t('conn.thType') }}</th>
                <th class="py-3 px-3">{{ t('conn.thTemplate') }}</th>
                <th class="py-3 px-3">{{ t('conn.thTags') }}</th>
                <th class="py-3 px-3">{{ t('conn.thHostPort') }}</th>
                <th class="py-3 px-3">{{ t('conn.thStatus') }}</th>
                <th class="py-3 px-3 text-right">{{ t('conn.thActions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr
                v-for="dev in filteredDevices"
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
                    :class="dev.category === 'server' || dev.device_type === 'linux' ? 'warm-tag-teal' : 'warm-tag-coral'"
                  >
                    {{ dev.category || (dev.device_type === 'linux' ? 'server' : 'network') }}
                  </span>
                </td>
                <!-- 采集模板 -->
                <td class="py-3.5 px-3">
                  <code
                    v-if="dev.collector_template"
                    class="px-2 py-0.5 rounded bg-[var(--theme-border-subtle)] font-mono text-[11px] text-[var(--theme-text-title)] border border-[var(--theme-border)]"
                  >
                    {{ dev.collector_template }}
                  </code>
                  <span v-else class="text-[11px] text-[var(--theme-text-muted)] italic">
                    {{ t('conn.noCollector') }}
                  </span>
                </td>
                <!-- 标签 (Tags) -->
                <td class="py-3.5 px-3">
                  <div v-if="dev.tags && dev.tags.length > 0" class="flex flex-wrap gap-1 max-w-[220px]">
                    <button
                      v-for="tg in dev.tags"
                      :key="tg"
                      @click="toggleTagFilter(tg)"
                      class="cursor-pointer text-[10px] px-1.5 py-0.5 rounded font-mono transition-all"
                      :class="selectedFilterTag === tg ? 'bg-[var(--theme-primary)] text-white font-bold' : 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:opacity-80'"
                      :title="`点击按 #${tg} 筛选`"
                    >
                      #{{ tg }}
                    </button>
                  </div>
                  <span v-else class="text-[11px] text-[var(--theme-text-muted)]">-</span>
                </td>
                <td class="py-3.5 px-3 font-mono text-[var(--theme-text-body)]">
                  <div class="flex items-center gap-1.5 flex-wrap">
                    <span
                      class="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold tracking-wider uppercase border inline-flex items-center shadow-xs"
                      :class="getProtocolBadgeClass(dev.protocol)"
                    >
                      {{ (dev.protocol || 'ssh').toUpperCase() }}
                    </span>
                    <span>{{ dev.host }}:{{ dev.port }}</span>
                  </div>
                </td>
                <td class="py-3.5 px-3">
                  <span
                    class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border"
                    :class="dev.status === 'online' ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30' : dev.status === 'warning' ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30' : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30'"
                  >
                    <span class="w-1.5 h-1.5 rounded-full" :class="dev.status === 'online' ? 'bg-emerald-500 animate-pulse' : dev.status === 'warning' ? 'bg-amber-500 animate-ping' : 'bg-rose-500'"></span>
                    {{ dev.status === 'online' ? (testedLatencies[dev.id] ? t('conn.statusLatency', { latency: testedLatencies[dev.id] }) : t('conn.statusReady')) : dev.status === 'warning' ? 'DEGRADED' : t('conn.statusOffline') }}
                  </span>
                </td>
                <td class="py-3.5 px-3 text-right">
                  <div class="flex items-center justify-end gap-1.5">
                    <!-- 编辑配置按钮 -->
                    <button
                      @click="openEditModal(dev)"
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] transition-colors flex items-center gap-1 shadow-sm"
                      :title="t('conn.editAction')"
                    >
                      <svg class="w-3 h-3 text-[var(--theme-text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                        <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                      </svg>
                      <span>{{ t('conn.editAction') }}</span>
                    </button>
                    <!-- 打开终端按钮 (仅对 CLI 流协议 SSH / Telnet 开放) -->
                    <button
                      v-if="isCliProtocol(dev.protocol)"
                      @click="openTerminal(dev)"
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] transition-colors flex items-center gap-1 shadow-sm"
                      :title="t('conn.openTerminal')"
                    >
                      <svg class="w-3 h-3 text-[var(--theme-primary)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="4 17 10 11 4 5"></polyline>
                        <line x1="12" y1="19" x2="20" y2="19"></line>
                      </svg>
                      <span>{{ t('conn.openTerminal') }}</span>
                    </button>
                    <button
                      v-else
                      disabled
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-muted)] border border-[var(--theme-border-subtle)] opacity-40 cursor-not-allowed flex items-center gap-1 shadow-sm"
                      :title="t('conn.terminalNotSupported')"
                    >
                      <svg class="w-3 h-3 text-[var(--theme-text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="4 17 10 11 4 5"></polyline>
                        <line x1="12" y1="19" x2="20" y2="19"></line>
                      </svg>
                      <span>{{ t('conn.terminalDisabled') }}</span>
                    </button>
                    <!-- 测试连接按钮 -->
                    <button
                      @click="testSingleConnection(dev)"
                      :disabled="testingDeviceId === dev.id"
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary)] hover:text-white transition-colors border border-[var(--theme-primary-border)]"
                    >
                      <span v-if="testingDeviceId === dev.id" class="animate-spin inline-block mr-1">◌</span>
                      <span>{{ t('conn.testConnection') }}</span>
                    </button>
                    <!-- 删除设备按钮 -->
                    <button
                      @click="handleDeleteDevice(dev)"
                      :disabled="deletingDeviceId === dev.id"
                      class="p-1.5 rounded-lg text-xs font-semibold text-[var(--theme-danger)] hover:bg-[var(--theme-danger-bg)] border border-transparent hover:border-[var(--theme-danger-border)] transition-colors flex items-center justify-center cursor-pointer disabled:opacity-50"
                      :title="t('conn.deleteDevice')"
                    >
                      <svg v-if="deletingDeviceId !== dev.id" class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6"></polyline>
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                      </svg>
                      <span v-else class="animate-spin text-[10px] w-3.5 h-3.5 flex items-center justify-center">◌</span>
                    </button>
                  </div>
                </td>
              </tr>
              <!-- 空结果状态提示 -->
              <tr v-if="filteredDevices.length === 0">
                <td colspan="7" class="py-12 text-center text-[var(--theme-text-muted)]">
                  <div class="flex flex-col items-center justify-center gap-2">
                    <span class="text-2xl">🔍</span>
                    <span class="text-xs">{{ t('conn.emptyFiltered') }}</span>
                    <button
                      v-if="selectedFilterTag || searchQuery"
                      @click="clearFilters"
                      class="mt-1 text-xs text-[var(--theme-primary)] hover:underline font-medium"
                    >
                      {{ t('conn.clearFilter') }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 直连设备配置弹窗 (新建 / 编辑复用) -->
    <div
      v-if="showCreateModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4"
    >
      <div class="w-full max-w-lg max-h-[90vh] overflow-y-auto p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl space-y-4 animate-card-enter">
        <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
          <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
            {{ modalMode === 'create' ? t('conn.modalTitle') : t('conn.editModalTitle') }}
          </h3>
          <button @click="showCreateModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-sm">✕</button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <!-- 设备名称 -->
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formName') }}</label>
            <input v-model="newDevice.name" type="text" placeholder="如：SW-ACCESS-FLOOR-3" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>

          <!-- 设备类型 -->
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formType') }}</label>
            <select v-model="newDevice.type" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none">
              <option value="network">{{ t('conn.formNetwork') }}</option>
              <option value="server">{{ t('conn.formServer') }}</option>
            </select>
          </div>

          <!-- 连接协议选择 (Protocol Pills) -->
          <div class="sm:col-span-2 space-y-1.5">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formProtocol') }}</label>
            <div class="grid grid-cols-3 sm:grid-cols-6 gap-1.5">
              <button
                v-for="p in protocolsList"
                :key="p.id"
                type="button"
                @click="selectProtocol(p.id)"
                class="px-2.5 py-1.5 rounded-xl text-xs font-semibold text-center transition-all flex flex-col items-center justify-center gap-0.5 border"
                :class="newDevice.protocol === p.id
                  ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] border-[var(--theme-primary)] shadow-sm'
                  : 'bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-body)] hover:text-[var(--theme-text-title)] border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)]'"
              >
                <span class="tracking-wide font-mono text-[11px]">{{ p.name }}</span>
                <span class="text-[9px] opacity-75 font-mono">:{{ defaultPorts[p.id] }}</span>
              </button>
            </div>
          </div>

          <!-- 采集模板选择与动态命令预览 -->
          <div class="sm:col-span-2 space-y-2">
            <div class="flex items-center justify-between">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formCollectorTemplate') }}</label>
              <span class="text-[10px] text-[var(--theme-text-muted)]">留空则不执行巡检命令，跳过快照采集</span>
            </div>
            <select
              v-model="selectedCollectorTemplate"
              @change="onCollectorTemplateChange"
              class="w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono text-xs text-[var(--theme-text-title)]"
            >
              <option value="">{{ t('conn.templateNone') }}</option>
              <option
                v-for="tpl in availableCollectorTemplates"
                :key="tpl.name"
                :value="tpl.name"
              >
                {{ tpl.name }} ({{ tpl.platform }} · {{ tpl.command_count }} 条命令{{ tpl.description ? ' - ' + tpl.description : '' }})
              </option>
              <option value="__custom__">{{ t('conn.templateCustom') }}</option>
            </select>
            <!-- 自定义模板输入框 -->
            <input
              v-if="selectedCollectorTemplate === '__custom__'"
              v-model="customCollectorTemplate"
              @input="onCustomCollectorTemplateInput"
              type="text"
              :placeholder="t('conn.templateCustomPlaceholder')"
              class="w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono text-xs text-[var(--theme-text-title)]"
            />

            <!-- 命令集实时预览卡片 (Preview Card) -->
            <div
              v-if="currentTemplatePreview"
              class="mt-2 p-3 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs space-y-2"
            >
              <div class="flex items-center justify-between text-[11px]">
                <div class="flex items-center gap-1.5 font-semibold text-[var(--theme-text-title)]">
                  <span>📋 采集命令预览:</span>
                  <span class="font-mono text-[var(--theme-primary)]">{{ currentTemplatePreview.name }}</span>
                </div>
                <div class="text-[10px] text-[var(--theme-text-muted)] font-mono">
                  共 {{ currentTemplatePreview.commands.length }} 条命令 · 默认超时 {{ currentTemplatePreview.default_timeout_sec }}s
                </div>
              </div>
              <div class="max-h-40 overflow-y-auto space-y-1.5 font-mono text-[11px] pr-1">
                <div
                  v-for="(cmd, cIdx) in currentTemplatePreview.commands"
                  :key="cIdx"
                  class="p-1.5 rounded-lg bg-[var(--theme-bg-card)] border border-[var(--theme-border-subtle)] flex items-start justify-between gap-2"
                >
                  <div class="flex-1 min-w-0">
                    <div class="font-semibold text-[var(--theme-text-title)] truncate">{{ cmd.command }}</div>
                    <div v-if="cmd.description" class="text-[10px] text-[var(--theme-text-muted)] truncate">{{ cmd.description }}</div>
                  </div>
                  <div class="flex items-center gap-1 flex-shrink-0 text-[10px]">
                    <span
                      class="px-1.5 py-0.5 rounded font-semibold"
                      :class="cmd.is_critical ? 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]'"
                    >
                      {{ cmd.is_critical ? 'CRITICAL' : 'OPTIONAL' }}
                    </span>
                    <span class="px-1.5 py-0.5 rounded bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                      {{ cmd.timeout_sec }}s
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 标签 Tags (支持键入过滤与已有标签下拉浮层) -->
          <div class="sm:col-span-2 relative">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formTags') }}</label>
            <div class="flex gap-2 mt-1">
              <input
                v-model="newTagInput"
                @focus="isTagDropdownOpen = true"
                @blur="handleTagInputBlur"
                @keydown.enter.prevent="addTag"
                type="text"
                :placeholder="t('conn.tagPlaceholder')"
                class="flex-1 px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none text-xs"
              />
              <button
                type="button"
                @click="addTag"
                class="px-3 py-2 rounded-xl bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] hover:bg-[var(--theme-primary)] hover:text-white font-semibold transition-all text-xs"
              >
                {{ t('conn.tagAddBtn') }}
              </button>
            </div>

            <!-- 动态标签选择浮层 (键入实时过滤 / 点击快速加入) -->
            <div
              v-if="isTagDropdownOpen"
              class="absolute z-20 left-0 right-0 mt-1 max-h-48 overflow-y-auto rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-xl p-2 space-y-1 animate-card-enter"
            >
              <div class="text-[10px] text-[var(--theme-text-muted)] font-medium px-1.5 pb-1 border-b border-[var(--theme-border-subtle)]">
                {{ t('conn.tagDropdownPrompt') }}
              </div>

              <!-- 已有标签候选列表 -->
              <div v-if="filteredAvailableTags.length > 0" class="max-h-32 overflow-y-auto space-y-0.5 pt-1">
                <button
                  v-for="item in filteredAvailableTags"
                  :key="item.name"
                  type="button"
                  @mousedown.prevent="selectTagFromDropdown(item.name)"
                  class="w-full text-left px-2 py-1.5 rounded-lg hover:bg-[var(--theme-primary-bg)] hover:text-[var(--theme-primary)] text-xs flex items-center justify-between transition-colors group"
                >
                  <span class="font-mono text-[var(--theme-text-title)] group-hover:text-[var(--theme-primary)]">#{{ item.name }}</span>
                  <span class="text-[10px] text-[var(--theme-text-muted)] font-mono">已有 {{ item.count }} 台</span>
                </button>
              </div>

              <!-- 无候选但有输入时的提示 -->
              <div v-else-if="newTagInput.trim()" class="px-2 py-1.5 text-[11px] text-[var(--theme-text-muted)]">
                {{ t('conn.tagNoMatches') }}
              </div>

              <!-- 快捷创建全新标签入口 -->
              <div
                v-if="newTagInput.trim() && !newDevice.tags.includes(newTagInput.trim().replace(/^#+/, ''))"
                @mousedown.prevent="addTag"
                class="pt-1.5 border-t border-[var(--theme-border-subtle)] px-2 py-1 text-[11px] text-[var(--theme-primary)] hover:underline cursor-pointer flex items-center gap-1 font-mono"
              >
                <span>+</span>
                <span>{{ t('conn.tagCreateNew', { tag: newTagInput.trim().replace(/^#+/, '') }) }}</span>
              </div>
            </div>

            <!-- 已添加标签 Chips -->
            <div v-if="newDevice.tags.length > 0" class="flex flex-wrap gap-1.5 mt-2">
              <span
                v-for="(tag, idx) in newDevice.tags"
                :key="tag"
                class="inline-flex items-center gap-1.5 text-[11px] px-2 py-0.5 rounded-lg bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-mono border border-[var(--theme-primary-border)]"
              >
                #{{ tag }}
                <button
                  type="button"
                  @click="removeTag(idx)"
                  class="hover:text-[var(--theme-danger)] text-xs leading-none"
                  title="删除标签"
                >
                  ✕
                </button>
              </span>
            </div>
          </div>

          <!-- IP 与 端口 -->
          <div class="sm:col-span-2">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formIpPort') }}</label>
            <div class="flex gap-2">
              <input v-model="newDevice.ip" type="text" placeholder="如：192.168.1.100" class="mt-1 flex-1 px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono placeholder:text-[var(--theme-text-muted)]" />
              <div class="flex items-center gap-1.5 mt-1">
                <span class="text-xs text-[var(--theme-text-muted)]">:</span>
                <input
                  v-model.number="newDevice.port"
                  @input="onPortInput"
                  type="number"
                  class="w-20 px-2 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono text-center"
                />
              </div>
            </div>
          </div>

          <!-- 协议专属参数与凭据面板 (Protocol-Tailored Sub-Panel) -->
          <div class="sm:col-span-2 p-3.5 rounded-xl bg-[var(--theme-bg-card-secondary)]/60 border border-[var(--theme-border)] space-y-3">
            <div class="flex items-center justify-between border-b border-[var(--theme-border-subtle)] pb-2">
              <span class="font-bold text-[11px] text-[var(--theme-text-title)] tracking-wide uppercase flex items-center gap-1.5">
                <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)]"></span>
                {{ (newDevice.protocol || 'ssh').toUpperCase() }} {{ t('conn.thProtocol') }}
              </span>
              <span class="text-[10px] text-[var(--theme-text-muted)] font-mono">
                Port {{ newDevice.port }}
              </span>
            </div>

            <!-- SSH 参数面板 -->
            <div v-if="newDevice.protocol === 'ssh'" class="space-y-2.5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                  <input v-model="newDevice.username" type="text" placeholder="如：root 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                </div>
                <div>
                  <div class="flex items-center justify-between">
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
                    <span v-if="modalMode === 'edit'" class="text-[9px] text-[var(--theme-text-muted)]">{{ t('conn.passwordKeepHint') }}</span>
                  </div>
                  <div class="relative mt-1">
                    <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                    <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                      <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                      <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    </button>
                  </div>
                </div>
              </div>
              <div>
                <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formEnableSecret') }}</label>
                <div class="relative mt-1">
                  <input v-model="newDevice.enable_secret" :type="showEnableSecret ? 'text' : 'password'" placeholder="特权 enable 密码 (可选)" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                  <button type="button" @click="showEnableSecret = !showEnableSecret" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showEnableSecret ? '隐藏密码' : '显示密码'">
                    <svg v-if="showEnableSecret" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                    <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                  </button>
                </div>
              </div>
              <div>
                <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPrivateKey') }}</label>
                <textarea v-model="newDevice.private_key" rows="2" placeholder="-----BEGIN OPENSSH PRIVATE KEY----- (可选)" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono text-[11px] resize-none placeholder:text-[var(--theme-text-muted)]"></textarea>
              </div>
            </div>

            <!-- NETCONF 参数面板 -->
            <div v-else-if="newDevice.protocol === 'netconf'" class="space-y-2.5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                  <input v-model="newDevice.username" type="text" placeholder="如：root 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                </div>
                <div>
                  <div class="flex items-center justify-between">
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
                    <span v-if="modalMode === 'edit'" class="text-[9px] text-[var(--theme-text-muted)]">{{ t('conn.passwordKeepHint') }}</span>
                  </div>
                  <div class="relative mt-1">
                    <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                    <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                      <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                      <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    </button>
                  </div>
                </div>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.netconfTransport') }}</label>
                  <select v-model="newDevice.protocol_options.transport" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none">
                    <option value="ssh">SSH Subsystem (RFC 6242, 默认)</option>
                    <option value="tls">TLS Direct (RFC 7589)</option>
                  </select>
                </div>
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.netconfDatastore') }}</label>
                  <select v-model="newDevice.protocol_options.datastore" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none">
                    <option value="running">running (运行库, 默认)</option>
                    <option value="candidate">candidate (候选库)</option>
                  </select>
                </div>
              </div>
            </div>

            <!-- RESTCONF 参数面板 -->
            <div v-else-if="newDevice.protocol === 'restconf'" class="space-y-2.5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formRootPath') }}</label>
                  <input v-model="newDevice.protocol_options.root_path" type="text" placeholder="/restconf" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono" />
                </div>
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                  <input v-model="newDevice.username" type="text" placeholder="如：root 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                </div>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <div class="flex items-center justify-between">
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
                    <span v-if="modalMode === 'edit'" class="text-[9px] text-[var(--theme-text-muted)]">{{ t('conn.passwordKeepHint') }}</span>
                  </div>
                  <div class="relative mt-1">
                    <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                    <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                      <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                      <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    </button>
                  </div>
                </div>
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formToken') }}</label>
                  <div class="relative mt-1">
                    <input v-model="newDevice.token" :type="showToken ? 'text' : 'password'" placeholder="Bearer Token (可选)" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono placeholder:text-[var(--theme-text-muted)]" />
                    <button type="button" @click="showToken = !showToken" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showToken ? '隐藏令牌' : '显示令牌'">
                      <svg v-if="showToken" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                      <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    </button>
                  </div>
                </div>
              </div>
              <div class="flex items-center gap-2 pt-1">
                <input
                  id="restconf-tls-verify"
                  v-model="newDevice.protocol_options.tls_verify"
                  type="checkbox"
                  class="rounded accent-[var(--theme-primary)]"
                />
                <label for="restconf-tls-verify" class="text-[11px] text-[var(--theme-text-body)] cursor-pointer">
                  {{ t('conn.formTlsVerify') }} (未勾选时将跳过自签名证书验证)
                </label>
              </div>
            </div>

            <!-- Vendor REST (eAPI / NX-API) 参数面板 -->
            <div v-else-if="newDevice.protocol === 'vendor_api'" class="space-y-2.5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formVendorType') }}</label>
                  <select v-model="newDevice.protocol_options.vendor_type" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none">
                    <option value="arista_eapi">{{ t('conn.formVendorArista') }}</option>
                    <option value="cisco_nxapi">{{ t('conn.formVendorCisco') }}</option>
                  </select>
                </div>
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                  <input v-model="newDevice.username" type="text" placeholder="如：root 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                </div>
              </div>
              <div>
                <div class="flex items-center justify-between">
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
                  <span v-if="modalMode === 'edit'" class="text-[9px] text-[var(--theme-text-muted)]">{{ t('conn.passwordKeepHint') }}</span>
                </div>
                <div class="relative mt-1">
                  <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                  <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                    <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                    <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                  </button>
                </div>
              </div>
              <div class="flex items-center gap-4 pt-1">
                <label class="inline-flex items-center gap-1.5 text-[11px] text-[var(--theme-text-body)] cursor-pointer">
                  <input v-model="newDevice.protocol_options.use_ssl" type="checkbox" class="rounded accent-[var(--theme-primary)]" />
                  <span>{{ t('conn.formUseSsl') }}</span>
                </label>
                <label class="inline-flex items-center gap-1.5 text-[11px] text-[var(--theme-text-body)] cursor-pointer">
                  <input v-model="newDevice.protocol_options.tls_verify" type="checkbox" class="rounded accent-[var(--theme-primary)]" />
                  <span>{{ t('conn.formTlsVerify') }}</span>
                </label>
              </div>
            </div>

            <!-- Telnet 参数面板 -->
            <div v-else-if="newDevice.protocol === 'telnet'" class="space-y-2.5">
              <div class="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-500 text-[11px] leading-relaxed">
                {{ t('conn.telnetWarning') }}
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                  <input v-model="newDevice.username" type="text" placeholder="如：root 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                </div>
                <div>
                  <div class="flex items-center justify-between">
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
                    <span v-if="modalMode === 'edit'" class="text-[9px] text-[var(--theme-text-muted)]">{{ t('conn.passwordKeepHint') }}</span>
                  </div>
                  <div class="relative mt-1">
                    <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                    <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                      <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                      <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    </button>
                  </div>
                </div>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formTelnetEncoding') }}</label>
                  <select v-model="newDevice.protocol_options.telnet_encoding" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono">
                    <option value="utf-8">UTF-8</option>
                    <option value="latin-1">Latin-1 (ISO-8859-1)</option>
                    <option value="gbk">GBK (简体中文老旧设备)</option>
                  </select>
                </div>
                <div>
                  <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPromptPattern') }}</label>
                  <input v-model="newDevice.protocol_options.telnet_prompt_pattern" type="text" placeholder="默认: [>#$]" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono" />
                </div>
              </div>
            </div>

            <!-- SNMP 参数面板 -->
            <div v-else-if="newDevice.protocol === 'snmp'" class="space-y-2.5">
              <div class="p-2.5 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 text-[11px] leading-relaxed">
                {{ t('conn.snmpWarning') }}
              </div>
              <div>
                <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formSnmpVersion') }}</label>
                <select v-model="newDevice.protocol_options.snmp_version" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono">
                  <option value="v2c">SNMP v2c (Community 团体字模式)</option>
                  <option value="v3">SNMP v3 (USM 安全认证与加密模式)</option>
                </select>
              </div>

              <!-- SNMP v2c -->
              <div v-if="newDevice.protocol_options.snmp_version === 'v2c'">
                <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formSnmpCommunity') }}</label>
                <input v-model="newDevice.community" type="text" placeholder="public" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono" />
              </div>

              <!-- SNMP v3 -->
              <div v-else class="space-y-2.5">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
                    <input v-model="newDevice.username" type="text" placeholder="如：snmpuser 或 admin" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)]" />
                  </div>
                  <div>
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formSnmpSecLevel') }}</label>
                    <select v-model="newDevice.protocol_options.snmp_security_level" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono">
                      <option value="authPriv">authPriv (认证且加密)</option>
                      <option value="authNoPriv">authNoPriv (认证不加密)</option>
                      <option value="noAuthNoPriv">noAuthNoPriv (不认证不加密)</option>
                    </select>
                  </div>
                </div>
                <div v-if="newDevice.protocol_options.snmp_security_level !== 'noAuthNoPriv'" class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formSnmpAuthProto') }}</label>
                    <select v-model="newDevice.protocol_options.snmp_auth_protocol" class="mt-1 w-full px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none font-mono">
                      <option value="SHA">SHA / SHA-1</option>
                      <option value="SHA256">SHA-256</option>
                      <option value="MD5">MD5</option>
                    </select>
                  </div>
                  <div>
                    <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formSnmpAuthPass') }}</label>
                    <div class="relative mt-1">
                      <input v-model="newDevice.password" :type="showPassword ? 'text' : 'password'" placeholder="••••••••" class="w-full pr-9 px-3 py-1.5 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] focus:outline-none placeholder:text-[var(--theme-text-muted)] font-mono" />
                      <button type="button" @click="showPassword = !showPassword" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] transition-colors p-0.5 cursor-pointer" :title="showPassword ? '隐藏密码' : '显示密码'">
                        <svg v-if="showPassword" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                        <svg v-else class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="flex items-center justify-between gap-2 pt-3 border-t border-[var(--theme-border)]">
          <div>
            <button
              v-if="modalMode === 'edit'"
              type="button"
              @click="handleDeleteFromModal"
              :disabled="isDeleting"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] hover:bg-[var(--theme-danger)] hover:text-white border border-[var(--theme-danger-border)] transition-all flex items-center gap-1.5 cursor-pointer shadow-xs disabled:opacity-50"
              :title="t('conn.deleteDevice')"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"></polyline>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
              </svg>
              <span v-if="isDeleting" class="animate-spin text-[10px]">◌</span>
              <span>{{ t('conn.deleteDevice') }}</span>
            </button>
          </div>

          <div class="flex items-center gap-2">
            <button @click="showCreateModal = false" class="btn-reject text-xs py-1.5 px-3">{{ t('conn.cancel') }}</button>
            <button @click="handleSaveDevice" :disabled="isSubmitting || isDeleting" class="btn-approve text-xs py-1.5 px-4">
              <span v-if="isSubmitting" class="animate-spin mr-1">◌</span>
              <span>{{ modalMode === 'create' ? t('conn.save') : t('conn.saveEdit') }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 全局设备标签池管理模态窗 (Tag Pool Management Modal) -->
    <Transition name="modal-zoom">
      <div
        v-if="showTagPoolModal"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
        @click.self="showTagPoolModal = false"
      >
        <div
          class="modal-dialog-content w-full max-w-xl max-h-[85vh] flex flex-col rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl overflow-hidden"
        >
        <!-- 弹窗标题 -->
        <div class="flex items-center justify-between px-6 py-4 border-b border-[var(--theme-border)] flex-shrink-0">
          <div class="flex items-center gap-2.5">
            <div class="w-8 h-8 rounded-lg bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] flex items-center justify-center">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"></path>
                <line x1="7" y1="7" x2="7.01" y2="7"></line>
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('conn.tagPoolTitle') }}</h3>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">{{ t('conn.tagPoolSubtitle') }}</p>
            </div>
          </div>
          <button
            @click="showTagPoolModal = false"
            class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-sm p-1.5 rounded-lg hover:bg-[var(--theme-border-subtle)] transition-colors cursor-pointer"
          >
            ✕
          </button>
        </div>

        <!-- 顶部添加新标签条 -->
        <div class="px-6 py-3.5 bg-[var(--theme-bg-card-secondary)] border-b border-[var(--theme-border)] flex-shrink-0">
          <div class="flex items-center gap-2">
            <div class="relative flex-1">
              <span class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--theme-primary)] font-mono text-xs font-bold">#</span>
              <input
                v-model="newPoolTagInput"
                @keydown.enter.prevent="addTagToPool"
                type="text"
                :placeholder="t('conn.tagPoolAddPlaceholder')"
                class="w-full pl-7 pr-3 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] placeholder-[var(--theme-text-muted)] focus:outline-none focus:border-[var(--theme-primary)] transition-colors font-mono"
              />
            </div>
            <button
              @click="addTagToPool"
              class="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-xs transition-all flex items-center gap-1 cursor-pointer flex-shrink-0"
            >
              <span>+</span>
              <span>{{ t('conn.tagPoolAddBtn') }}</span>
            </button>
          </div>
        </div>

        <!-- 标签列表展示区 -->
        <div class="flex-1 overflow-y-auto px-6 py-4 space-y-2.5">
          <div v-if="allUniqueTags.length > 0" class="space-y-2">
            <div
              v-for="item in allUniqueTags"
              :key="item.name"
              class="p-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-border-active)] transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-3 group"
            >
              <!-- 标签名与关联设备信息 -->
              <div class="min-w-0 flex-1">
                <!-- 重命名输入框状态 -->
                <div v-if="editingTagOldName === item.name" class="flex items-center gap-2 flex-wrap">
                  <span class="text-xs font-mono font-bold text-[var(--theme-primary)]">#</span>
                  <input
                    v-model="editingTagNewName"
                    @keydown.enter.prevent="confirmRenameTag"
                    @keydown.esc="cancelRenameTag"
                    type="text"
                    class="px-2.5 py-1 rounded-lg text-xs bg-[var(--theme-bg-card)] border border-[var(--theme-primary)] text-[var(--theme-text-title)] font-mono focus:outline-none w-44"
                    autoFocus
                  />
                  <button
                    @click="confirmRenameTag"
                    :disabled="isTagPoolUpdating"
                    class="px-2 py-1 rounded-md text-[11px] font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 transition-all cursor-pointer"
                  >
                    {{ t('conn.tagPoolSaveRename') }}
                  </button>
                  <button
                    @click="cancelRenameTag"
                    class="px-2 py-1 rounded-md text-[11px] font-medium border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] cursor-pointer"
                  >
                    {{ t('conn.tagPoolCancelRename') }}
                  </button>
                </div>

                <!-- 正常展示状态 -->
                <div v-else>
                  <div class="flex items-center gap-2 flex-wrap">
                    <span class="px-2 py-0.5 rounded-lg text-xs font-mono font-bold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
                      #{{ item.name }}
                    </span>
                    <span class="text-[11px] font-medium" :class="item.count > 0 ? 'text-[var(--theme-text-title)]' : 'text-[var(--theme-text-muted)]'">
                      {{ item.count > 0 ? t('conn.tagPoolDeviceCount', { count: item.count }) : t('conn.tagPoolEmptyDevices') }}
                    </span>
                  </div>

                  <!-- 关联设备名称列表预览 -->
                  <div v-if="item.devices.length > 0" class="mt-1.5 flex items-center gap-1.5 flex-wrap">
                    <span class="text-[10px] text-[var(--theme-text-muted)]">关联:</span>
                    <span
                      v-for="d in item.devices.slice(0, 5)"
                      :key="d.id"
                      class="px-1.5 py-0.2 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)]"
                    >
                      {{ d.name }}
                    </span>
                    <span v-if="item.devices.length > 5" class="text-[10px] text-[var(--theme-text-muted)] font-mono">
                      +{{ item.devices.length - 5 }} 台...
                    </span>
                  </div>
                </div>
              </div>

              <!-- 右侧快捷操作按钮 -->
              <div v-if="editingTagOldName !== item.name" class="flex items-center gap-1.5 flex-shrink-0">
                <button
                  @click="startRenameTag(item.name)"
                  :disabled="isTagPoolUpdating"
                  class="px-2.5 py-1 rounded-lg text-xs font-medium border border-[var(--theme-border)] bg-[var(--theme-bg-card)] hover:border-[var(--theme-primary)] hover:text-[var(--theme-primary)] text-[var(--theme-text-body)] transition-colors cursor-pointer flex items-center gap-1"
                >
                  <svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                  </svg>
                  <span>{{ t('conn.tagPoolRenameBtn') }}</span>
                </button>
                <button
                  @click="deleteTagFromPool(item.name)"
                  :disabled="isTagPoolUpdating"
                  class="px-2.5 py-1 rounded-lg text-xs font-medium border border-rose-500/20 text-rose-500 hover:bg-rose-500/10 transition-colors cursor-pointer flex items-center gap-1"
                  :title="t('conn.tagPoolDeleteBtn')"
                >
                  <svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                  </svg>
                  <span>{{ t('conn.tagPoolDeleteBtn') }}</span>
                </button>
              </div>
            </div>
          </div>

          <div v-else class="text-center py-10 text-xs text-[var(--theme-text-muted)] border border-dashed border-[var(--theme-border)] rounded-xl">
            {{ t('conn.tagPoolEmpty') }}
          </div>
        </div>

        <!-- 底部关闭按钮 -->
        <div class="px-6 py-3.5 border-t border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-center justify-end flex-shrink-0">
          <button
            @click="showTagPoolModal = false"
            class="px-4 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-all cursor-pointer"
          >
            {{ t('conn.tagPoolClose') }}
          </button>
        </div>
      </div>
    </div>
    </Transition>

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
import { ref, computed, inject, onMounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useTerminalStore } from "../stores/terminalStore";
import { useI18n } from "../i18n";
import { api } from "../api/client";
import type {
  DeviceItem,
  ConnectionProtocol,
  ProtocolOptions,
  CollectorTemplateSummaryItem,
  CollectorTemplateDetailItem,
} from "../types/models";

const protocolsList: { id: ConnectionProtocol; name: string }[] = [
  { id: "ssh", name: "SSH" },
  { id: "netconf", name: "NETCONF" },
  { id: "restconf", name: "RESTCONF" },
  { id: "vendor_api", name: "VENDOR REST" },
  { id: "telnet", name: "TELNET" },
  { id: "snmp", name: "SNMP" },
];

const defaultPorts: Record<ConnectionProtocol, number> = {
  ssh: 22,
  netconf: 830,
  restconf: 443,
  vendor_api: 443,
  telnet: 23,
  snmp: 161,
};

function isCliProtocol(proto?: string): boolean {
  const p = (proto || "ssh").toLowerCase();
  return p === "ssh" || p === "telnet";
}

function getProtocolBadgeClass(proto?: string): string {
  switch ((proto || "ssh").toLowerCase()) {
    case "ssh":
      return "bg-zinc-800 text-zinc-200 border-zinc-700";
    case "netconf":
      return "bg-emerald-950/60 text-emerald-400 border-emerald-800/60";
    case "restconf":
      return "bg-sky-950/60 text-sky-400 border-sky-800/60";
    case "vendor_api":
      return "bg-purple-950/60 text-purple-400 border-purple-800/60";
    case "telnet":
      return "bg-amber-950/60 text-amber-400 border-amber-800/60";
    case "snmp":
      return "bg-cyan-950/60 text-cyan-400 border-cyan-800/60";
    default:
      return "bg-zinc-800 text-zinc-200 border-zinc-700";
  }
}

const deviceStore = useDeviceStore();
const terminalStore = useTerminalStore();
const { t } = useI18n();
const navigateToView = inject<((view: string) => void)>("navigateToView");

const toastMsg = ref("");
function showToast(msg: string) {
  toastMsg.value = msg;
  setTimeout(() => {
    toastMsg.value = "";
  }, 3000);
}

// 动态采集模板状态与命令实时预览
const availableCollectorTemplates = ref<CollectorTemplateSummaryItem[]>([]);
const currentTemplatePreview = ref<CollectorTemplateDetailItem | null>(null);
const templateDetailCache = new Map<string, CollectorTemplateDetailItem>();

async function fetchCollectorTemplates() {
  try {
    availableCollectorTemplates.value = await api.getCollectorTemplates();
  } catch (err) {
    console.error("Failed to load collector templates:", err);
  }
}

onMounted(() => {
  deviceStore.fetchDevices();
  fetchCollectorTemplates();
});

function openTerminal(dev: DeviceItem) {
  terminalStore.setDevice(dev.id);
  deviceStore.selectedDeviceId = dev.id;
  if (navigateToView) {
    navigateToView("view-terminal");
  }
}

// 弹窗状态 (新建 / 编辑)
const showCreateModal = ref(false);
const modalMode = ref<"create" | "edit">("create");
const editingDeviceId = ref<string | null>(null);

const isTestingAll = ref(false);
const isSubmitting = ref(false);
const isDeleting = ref(false);
const deletingDeviceId = ref<string | null>(null);
const testingDeviceId = ref<string | null>(null);
const testedLatencies = ref<Record<string, number>>({});
const onlineDevicesCount = computed(() => deviceStore.devices.filter((d) => d.status === "online").length);

// 搜索与 Tag 筛选逻辑
const searchQuery = ref("");
const selectedFilterTag = ref<string | null>(null);

// 全局独立标签池持久化
const standaloneTags = ref<string[]>(loadStoredStandaloneTags());

function loadStoredStandaloneTags(): string[] {
  try {
    const raw = localStorage.getItem("hz_standalone_tags");
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveStandaloneTags() {
  localStorage.setItem("hz_standalone_tags", JSON.stringify(standaloneTags.value));
}

export interface TagPoolItem {
  name: string;
  count: number;
  devices: { id: string; name: string }[];
}

// 提取当前所有设备的唯一标签与计数（包含独立添加到标签池的标签与绑定设备清单）
const allUniqueTags = computed<TagPoolItem[]>(() => {
  const map = new Map<string, { count: number; devices: { id: string; name: string }[] }>();
  for (const dev of deviceStore.devices) {
    if (Array.isArray(dev.tags)) {
      for (const t of dev.tags) {
        if (!t) continue;
        const entry = map.get(t) || { count: 0, devices: [] };
        entry.count++;
        entry.devices.push({ id: dev.id, name: dev.name });
        map.set(t, entry);
      }
    }
  }
  for (const st of standaloneTags.value) {
    if (!map.has(st)) {
      map.set(st, { count: 0, devices: [] });
    }
  }
  return Array.from(map.entries())
    .map(([name, data]) => ({ name, count: data.count, devices: data.devices }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
});

// 全局标签池模态窗控制状态与操作方法
const showTagPoolModal = ref(false);
const newPoolTagInput = ref("");
const editingTagOldName = ref<string | null>(null);
const editingTagNewName = ref("");
const isTagPoolUpdating = ref(false);

function openTagPoolModal() {
  showTagPoolModal.value = true;
  editingTagOldName.value = null;
  newPoolTagInput.value = "";
}

function addTagToPool() {
  const val = newPoolTagInput.value.trim().replace(/^#+/, "");
  if (!val) return;
  if (!allUniqueTags.value.some((t) => t.name === val)) {
    standaloneTags.value.push(val);
    saveStandaloneTags();
    showToast(t("conn.tagPoolAddSuccess", { tag: val }));
  }
  newPoolTagInput.value = "";
}

function startRenameTag(tag: string) {
  editingTagOldName.value = tag;
  editingTagNewName.value = tag;
}

function cancelRenameTag() {
  editingTagOldName.value = null;
  editingTagNewName.value = "";
}

async function confirmRenameTag() {
  const oldTag = editingTagOldName.value;
  const newTag = editingTagNewName.value.trim().replace(/^#+/, "");
  if (!oldTag || !newTag || oldTag === newTag) {
    cancelRenameTag();
    return;
  }

  isTagPoolUpdating.value = true;
  try {
    const affectedDevices = deviceStore.devices.filter(
      (d) => Array.isArray(d.tags) && d.tags.includes(oldTag)
    );

    // 批量更新受影响的设备
    await Promise.allSettled(
      affectedDevices.map((dev) => {
        const nextTags = Array.from(
          new Set((dev.tags || []).map((t) => (t === oldTag ? newTag : t)))
        );
        return deviceStore.updateDevice(dev.id, {
          extra_metadata: {
            ...(dev.extra_metadata || {}),
            tags: nextTags,
          },
        });
      })
    );

    // 同步独立标签池
    if (standaloneTags.value.includes(oldTag)) {
      standaloneTags.value = standaloneTags.value.filter((t) => t !== oldTag);
      if (!standaloneTags.value.includes(newTag)) {
        standaloneTags.value.push(newTag);
      }
      saveStandaloneTags();
    }

    if (selectedFilterTag.value === oldTag) {
      selectedFilterTag.value = newTag;
    }

    showToast(t("conn.tagPoolUpdateSuccess", { oldTag, newTag, count: affectedDevices.length }));
    cancelRenameTag();
  } finally {
    isTagPoolUpdating.value = false;
  }
}

async function deleteTagFromPool(tag: string) {
  const affectedDevices = deviceStore.devices.filter(
    (d) => Array.isArray(d.tags) && d.tags.includes(tag)
  );
  if (
    !window.confirm(
      t("conn.tagPoolDeleteConfirm", { tag, count: affectedDevices.length })
    )
  ) {
    return;
  }

  isTagPoolUpdating.value = true;
  try {
    await Promise.allSettled(
      affectedDevices.map((dev) => {
        const nextTags = (dev.tags || []).filter((t) => t !== tag);
        return deviceStore.updateDevice(dev.id, {
          extra_metadata: {
            ...(dev.extra_metadata || {}),
            tags: nextTags,
          },
        });
      })
    );

    standaloneTags.value = standaloneTags.value.filter((t) => t !== tag);
    saveStandaloneTags();

    if (selectedFilterTag.value === tag) {
      selectedFilterTag.value = null;
    }

    showToast(t("conn.tagPoolDeleteSuccess", { tag, count: affectedDevices.length }));
  } finally {
    isTagPoolUpdating.value = false;
  }
}

function toggleTagFilter(tag: string) {
  if (selectedFilterTag.value === tag) {
    selectedFilterTag.value = null;
  } else {
    selectedFilterTag.value = tag;
  }
}

function clearFilters() {
  searchQuery.value = "";
  selectedFilterTag.value = null;
}

// 响应式过滤后的设备列表
const filteredDevices = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  const tagFilter = selectedFilterTag.value;

  return deviceStore.devices.filter((dev) => {
    // 1. Tag 胶囊精确匹配
    if (tagFilter) {
      if (!Array.isArray(dev.tags) || !dev.tags.includes(tagFilter)) {
        return false;
      }
    }

    // 2. 关键词模糊匹配 (名称、IP地址、包含的标签、采集模板)
    if (q) {
      const nameMatch = dev.name.toLowerCase().includes(q);
      const hostMatch = dev.host.toLowerCase().includes(q);
      const tagMatch = Array.isArray(dev.tags) && dev.tags.some((t) => t.toLowerCase().includes(q));
      const templateMatch = (dev.collector_template || "").toLowerCase().includes(q);
      if (!nameMatch && !hostMatch && !tagMatch && !templateMatch) {
        return false;
      }
    }

    return true;
  });
});

// 设备表单状态
const selectedCollectorTemplate = ref(""); // 默认留空，不采用采集器
const customCollectorTemplate = ref("");
const newTagInput = ref("");
const isTagDropdownOpen = ref(false);

const showPassword = ref(false);
const showEnableSecret = ref(false);
const showToken = ref(false);

const isPortManuallyEdited = ref(false);

function onPortInput() {
  isPortManuallyEdited.value = true;
}

function selectProtocol(proto: ConnectionProtocol) {
  const prevProto = newDevice.value.protocol;
  newDevice.value.protocol = proto;
  if (!isPortManuallyEdited.value || newDevice.value.port === defaultPorts[prevProto]) {
    newDevice.value.port = defaultPorts[proto];
    isPortManuallyEdited.value = false;
  }
}

const newDevice = ref({
  name: "",
  type: "network" as "network" | "server",
  protocol: "ssh" as ConnectionProtocol,
  ip: "",
  port: 22,
  username: "",
  password: "",
  tags: [] as string[],
  enable_secret: "",
  private_key: "",
  token: "",
  community: "public",
  protocol_options: {
    tls_verify: false,
    root_path: "/restconf",
    vendor_type: "arista_eapi",
    use_ssl: true,
    transport: "ssh",
    datastore: "running",
    telnet_encoding: "utf-8",
    telnet_prompt_pattern: "",
    snmp_version: "v2c",
    snmp_security_level: "authPriv",
    snmp_auth_protocol: "SHA",
    snmp_priv_protocol: "AES",
  } as ProtocolOptions,
});

// 动态标签候选列表 (排除已选标签，支持按当前输入模糊过滤)
const filteredAvailableTags = computed(() => {
  const currentTags = newDevice.value.tags;
  const q = newTagInput.value.trim().toLowerCase().replace(/^#+/, "");

  return allUniqueTags.value.filter((item) => {
    if (currentTags.includes(item.name)) return false;
    if (q) {
      return item.name.toLowerCase().includes(q);
    }
    return true;
  });
});

function handleTagInputBlur() {
  setTimeout(() => {
    isTagDropdownOpen.value = false;
  }, 200);
}

function selectTagFromDropdown(tagName: string) {
  if (!newDevice.value.tags.includes(tagName)) {
    newDevice.value.tags.push(tagName);
  }
  newTagInput.value = "";
  isTagDropdownOpen.value = false;
}

async function updateTemplatePreview(name: string) {
  const clean = name.trim();
  if (!clean || clean === "__custom__") {
    currentTemplatePreview.value = null;
    return;
  }
  if (templateDetailCache.has(clean)) {
    currentTemplatePreview.value = templateDetailCache.get(clean)!;
    return;
  }
  try {
    const detail = await api.getCollectorTemplateDetail(clean);
    templateDetailCache.set(clean, detail);
    currentTemplatePreview.value = detail;
  } catch {
    currentTemplatePreview.value = null;
  }
}

async function onCollectorTemplateChange() {
  const tpl = selectedCollectorTemplate.value;
  if (tpl.includes("cisco") || tpl.includes("huawei") || tpl.includes("arista")) {
    newDevice.value.type = "network";
  } else if (tpl.includes("linux") || tpl.includes("ubuntu")) {
    newDevice.value.type = "server";
  }
  await updateTemplatePreview(tpl);
}

async function onCustomCollectorTemplateInput() {
  if (customCollectorTemplate.value.trim()) {
    await updateTemplatePreview(customCollectorTemplate.value.trim());
  } else {
    currentTemplatePreview.value = null;
  }
}

function addTag() {
  const val = newTagInput.value.trim().replace(/^#+/, "");
  if (!val) return;
  if (!newDevice.value.tags.includes(val)) {
    newDevice.value.tags.push(val);
  }
  newTagInput.value = "";
  isTagDropdownOpen.value = false;
}

function removeTag(index: number) {
  newDevice.value.tags.splice(index, 1);
}

// 依据采集模板或资产类型安全兜底适配器类型
const computedPlatform = computed(() => {
  const tpl = (selectedCollectorTemplate.value === "__custom__"
    ? customCollectorTemplate.value
    : selectedCollectorTemplate.value
  ).trim().toLowerCase();

  if (tpl.includes("cisco")) return "cisco_ios";
  if (tpl.includes("huawei")) return "huawei_vrp";
  if (tpl.includes("arista")) return "arista_eos";
  if (tpl.includes("linux") || tpl.includes("ubuntu")) return "linux";

  return newDevice.value.type === "network" ? "cisco_ios" : "linux";
});

function openCreateModal() {
  modalMode.value = "create";
  editingDeviceId.value = null;
  isPortManuallyEdited.value = false;
  showPassword.value = false;
  showEnableSecret.value = false;
  showToken.value = false;
  newDevice.value = {
    name: "",
    type: "network",
    protocol: "ssh",
    ip: "",
    port: 22,
    username: "",
    password: "",
    tags: [],
    enable_secret: "",
    private_key: "",
    token: "",
    community: "public",
    protocol_options: {
      tls_verify: false,
      root_path: "/restconf",
      vendor_type: "arista_eapi",
      use_ssl: true,
      transport: "ssh",
      datastore: "running",
      telnet_encoding: "utf-8",
      telnet_prompt_pattern: "",
      snmp_version: "v2c",
      snmp_security_level: "authPriv",
      snmp_auth_protocol: "SHA",
      snmp_priv_protocol: "AES",
    },
  };
  selectedCollectorTemplate.value = "";
  customCollectorTemplate.value = "";
  currentTemplatePreview.value = null;
  newTagInput.value = "";
  isTagDropdownOpen.value = false;
  showCreateModal.value = true;
}

function openEditModal(dev: DeviceItem) {
  modalMode.value = "edit";
  editingDeviceId.value = dev.id;
  isPortManuallyEdited.value = true;
  showPassword.value = false;
  showEnableSecret.value = false;
  showToken.value = false;
  const proto = (dev.protocol || "ssh") as ConnectionProtocol;
  newDevice.value = {
    name: dev.name,
    type: dev.category || (dev.device_type === "linux" ? "server" : "network"),
    protocol: proto,
    ip: dev.host,
    port: dev.port,
    username: dev.extra_metadata?.username || "",
    password: "", // 保持留空，不修改凭据
    tags: Array.isArray(dev.tags) ? [...dev.tags] : [],
    enable_secret: "",
    private_key: "",
    token: "",
    community: "public",
    protocol_options: {
      tls_verify: dev.protocol_options?.tls_verify ?? false,
      root_path: dev.protocol_options?.root_path || "/restconf",
      vendor_type: dev.protocol_options?.vendor_type || "arista_eapi",
      use_ssl: dev.protocol_options?.use_ssl ?? true,
      transport: dev.protocol_options?.transport || "ssh",
      datastore: dev.protocol_options?.datastore || "running",
      telnet_encoding: dev.protocol_options?.telnet_encoding || "utf-8",
      telnet_prompt_pattern: dev.protocol_options?.telnet_prompt_pattern || "",
      snmp_version: dev.protocol_options?.snmp_version || "v2c",
      snmp_security_level: dev.protocol_options?.snmp_security_level || "authPriv",
      snmp_auth_protocol: dev.protocol_options?.snmp_auth_protocol || "SHA",
      snmp_priv_protocol: dev.protocol_options?.snmp_priv_protocol || "AES",
    },
  };

  const tpl = dev.collector_template || "";
  const match = availableCollectorTemplates.value.some((t) => t.name === tpl);
  if (match || !tpl) {
    selectedCollectorTemplate.value = tpl;
    customCollectorTemplate.value = "";
  } else {
    selectedCollectorTemplate.value = "__custom__";
    customCollectorTemplate.value = tpl;
  }

  if (tpl) {
    updateTemplatePreview(tpl);
  } else {
    currentTemplatePreview.value = null;
  }

  newTagInput.value = "";
  isTagDropdownOpen.value = false;
  showCreateModal.value = true;
}

async function testSingleConnection(dev: DeviceItem) {
  testingDeviceId.value = dev.id;
  try {
    const res = await deviceStore.testConnection(dev.id);
    const isSuccess = Boolean(res.success || res.is_alive);
    if (isSuccess) {
      testedLatencies.value[dev.id] = res.latency_ms;
      showToast(`[握手成功] ${dev.name} (${dev.host}:${dev.port}) 响应正常，延迟 ${res.latency_ms}ms。`);
      dev.status = "online";
    } else {
      showToast(`[探测告警] ${dev.name} 响应异常: ${res.message || res.error || "不可达"}`);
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
        const isSuccess = Boolean(res.success || res.is_alive);
        if (isSuccess) {
          testedLatencies.value[dev.id] = res.latency_ms;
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

async function handleSaveDevice() {
  if (!newDevice.value.name.trim()) return;
  isSubmitting.value = true;
  try {
    const finalTemplate = selectedCollectorTemplate.value === "__custom__"
      ? customCollectorTemplate.value.trim()
      : selectedCollectorTemplate.value.trim();

    const metadataTags = [...newDevice.value.tags];

    // 组装协议相关的认证凭据
    const creds: Record<string, string> = {};
    if (newDevice.value.username.trim()) creds.username = newDevice.value.username.trim();
    if (newDevice.value.password.trim()) creds.password = newDevice.value.password.trim();
    if (newDevice.value.token.trim()) creds.token = newDevice.value.token.trim();
    if (newDevice.value.community.trim()) creds.community = newDevice.value.community.trim();
    if (newDevice.value.enable_secret.trim()) creds.enable_secret = newDevice.value.enable_secret.trim();
    if (newDevice.value.private_key.trim()) creds.private_key = newDevice.value.private_key.trim();

    const hasCreds = Object.keys(creds).length > 0;

    let authType = "password";
    if (newDevice.value.protocol === "restconf" && newDevice.value.token.trim()) {
      authType = "token";
    } else if (newDevice.value.protocol === "snmp") {
      authType = newDevice.value.protocol_options.snmp_version === "v3" ? "snmpv3" : "community";
    }

    if (modalMode.value === "create") {
      const res = await fetch("/api/v1/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: newDevice.value.name.trim(),
          ip_address: newDevice.value.ip,
          port: newDevice.value.port,
          protocol: newDevice.value.protocol,
          protocol_options: newDevice.value.protocol_options,
          category: newDevice.value.type,
          platform: computedPlatform.value,
          auth_type: authType,
          credential_ref: `secret/devices/${newDevice.value.name.trim()}`,
          credentials: hasCreds ? creds : undefined,
          description: "用户通过驾驶舱登记的受管资产",
          extra_metadata: {
            env: "prod",
            tags: metadataTags,
            collector_template: finalTemplate || null,
          },
        }),
      });
      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `HTTP ${res.status}`);
      }
      await deviceStore.fetchDevices();
      showToast(`设备 ${newDevice.value.name} 已成功保存！`);
    } else {
      if (!editingDeviceId.value) return;
      const payload: any = {
        name: newDevice.value.name.trim(),
        ip_address: newDevice.value.ip,
        port: newDevice.value.port,
        protocol: newDevice.value.protocol,
        protocol_options: newDevice.value.protocol_options,
        category: newDevice.value.type,
        platform: computedPlatform.value,
        extra_metadata: {
          tags: metadataTags,
          collector_template: finalTemplate || null,
        },
      };

      if (newDevice.value.username.trim()) {
        payload.extra_metadata.username = newDevice.value.username.trim();
      }

      // Safe Edit Guard: Only attach credentials if the operator has actively entered a new password or secret
      const hasNewSecret = Boolean(
        newDevice.value.password.trim() ||
        newDevice.value.private_key.trim() ||
        newDevice.value.token.trim() ||
        newDevice.value.enable_secret.trim() ||
        (newDevice.value.protocol === 'snmp' && newDevice.value.community.trim() && newDevice.value.community.trim() !== 'public')
      );

      if (hasNewSecret) {
        payload.credentials = creds;
      }
      await deviceStore.updateDevice(editingDeviceId.value, payload);
      showToast(`设备 ${newDevice.value.name} 配置已成功更新！`);
    }

    showCreateModal.value = false;
  } catch (err: any) {
    showToast(`保存失败: ${err.message || err}`);
  } finally {
    isSubmitting.value = false;
  }
}

async function handleDeleteDevice(dev: DeviceItem) {
  const confirmMsg = t("conn.deleteConfirm", { name: dev.name });
  if (!window.confirm(confirmMsg)) return;

  deletingDeviceId.value = dev.id;
  try {
    await deviceStore.deleteDevice(dev.id);
    showToast(t("conn.deleteSuccess", { name: dev.name }));
    if (showCreateModal.value && editingDeviceId.value === dev.id) {
      showCreateModal.value = false;
      editingDeviceId.value = null;
    }
  } catch (err: any) {
    showToast(t("conn.deleteFailed", { error: err.message || err }));
  } finally {
    deletingDeviceId.value = null;
  }
}

async function handleDeleteFromModal() {
  if (!editingDeviceId.value) return;
  const dev = deviceStore.devices.find((d) => d.id === editingDeviceId.value);
  const devName = dev?.name || newDevice.value.name || editingDeviceId.value;
  const confirmMsg = t("conn.deleteConfirm", { name: devName });
  if (!window.confirm(confirmMsg)) return;

  isDeleting.value = true;
  try {
    await deviceStore.deleteDevice(editingDeviceId.value);
    showToast(t("conn.deleteSuccess", { name: devName }));
    showCreateModal.value = false;
    editingDeviceId.value = null;
  } catch (err: any) {
    showToast(t("conn.deleteFailed", { error: err.message || err }));
  } finally {
    isDeleting.value = false;
  }
}
</script>
