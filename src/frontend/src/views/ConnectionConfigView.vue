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
              {{ t('conn.onlineDevices', { count: deviceStore.devices.length }) }}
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

        <!-- 标签 (Tags) 快速过滤胶囊 -->
        <div v-if="allUniqueTags.length > 0" class="flex items-center gap-1.5 flex-wrap pt-0.5 text-xs">
          <span class="text-[var(--theme-text-muted)] text-[11px] font-medium mr-1">{{ t('conn.filterTag') }}:</span>
          <button
            @click="selectedFilterTag = null"
            class="px-2 py-0.5 rounded-lg text-[11px] font-medium transition-all"
            :class="selectedFilterTag === null ? 'bg-[var(--theme-primary)] text-white shadow-xs' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)] hover:bg-[var(--theme-border)]'"
          >
            {{ t('conn.filterAllTags') }}
          </button>
          <button
            v-for="tagItem in allUniqueTags"
            :key="tagItem.name"
            @click="toggleTagFilter(tagItem.name)"
            class="px-2 py-0.5 rounded-lg text-[11px] font-mono transition-all flex items-center gap-1"
            :class="selectedFilterTag === tagItem.name ? 'bg-[var(--theme-primary)] text-white shadow-xs' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-body)] hover:bg-[var(--theme-border)]'"
          >
            <span>#{{ tagItem.name }}</span>
            <span class="text-[9px] opacity-75">({{ tagItem.count }})</span>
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
                  {{ dev.host }}:{{ dev.port }}
                </td>
                <td class="py-3.5 px-3">
                  <span
                    class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold"
                    :class="dev.status === 'online' ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]' : 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]'"
                  >
                    <span class="w-1.5 h-1.5 rounded-full" :class="dev.status === 'online' ? 'bg-[var(--theme-primary)]' : 'bg-[var(--theme-danger)]'"></span>
                    {{ dev.status === 'online' ? (testedLatencies[dev.id] ? t('conn.statusLatency', { latency: testedLatencies[dev.id] }) : t('conn.statusReady')) : t('conn.statusOffline') }}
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
                    <!-- 打开终端按钮 -->
                    <button
                      @click="openTerminal(dev)"
                      class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-bg-card)] text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] transition-colors flex items-center gap-1 shadow-sm"
                      title="打开该设备的 Web-PTY 终端"
                    >
                      <svg class="w-3 h-3 text-[var(--theme-primary)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="4 17 10 11 4 5"></polyline>
                        <line x1="12" y1="19" x2="20" y2="19"></line>
                      </svg>
                      <span>{{ t('conn.openTerminal') }}</span>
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
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formIpPort') }}</label>
            <div class="flex gap-2">
              <input v-model="newDevice.ip" type="text" placeholder="10.10.3.1" class="mt-1 flex-1 px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono" />
              <input v-model.number="newDevice.port" type="number" class="mt-1 w-16 px-2 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none font-mono text-center" />
            </div>
          </div>

          <!-- 登录用户名 -->
          <div>
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formUser') }}</label>
            <input v-model="newDevice.username" type="text" placeholder="admin" class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none" />
          </div>

          <!-- 认证密码 -->
          <div class="sm:col-span-2">
            <div class="flex items-center justify-between">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('conn.formPassword') }}</label>
              <span v-if="modalMode === 'edit'" class="text-[10px] text-[var(--theme-text-muted)]">
                {{ t('conn.passwordKeepHint') }}
              </span>
            </div>
            <input
              v-model="newDevice.password"
              type="password"
              :placeholder="modalMode === 'edit' ? t('conn.passwordKeepHint') : '••••••••'"
              class="mt-1 w-full px-3 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] focus:outline-none"
            />
          </div>
        </div>

        <div class="flex items-center justify-end gap-2 pt-3 border-t border-[var(--theme-border)]">
          <button @click="showCreateModal = false" class="btn-reject text-xs py-1.5 px-3">{{ t('conn.cancel') }}</button>
          <button @click="handleSaveDevice" :disabled="isSubmitting" class="btn-approve text-xs py-1.5 px-4">
            <span v-if="isSubmitting" class="animate-spin mr-1">◌</span>
            <span>{{ modalMode === 'create' ? t('conn.save') : t('conn.saveEdit') }}</span>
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
import { ref, computed, inject, onMounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useTerminalStore } from "../stores/terminalStore";
import { useI18n } from "../i18n";
import { api } from "../api/client";
import type {
  DeviceItem,
  CollectorTemplateSummaryItem,
  CollectorTemplateDetailItem,
} from "../types/models";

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
const testingDeviceId = ref<string | null>(null);
const testedLatencies = ref<Record<string, number>>({});

// 搜索与 Tag 筛选逻辑
const searchQuery = ref("");
const selectedFilterTag = ref<string | null>(null);

// 提取当前所有设备的唯一标签与计数
const allUniqueTags = computed(() => {
  const counts: Record<string, number> = {};
  for (const dev of deviceStore.devices) {
    if (Array.isArray(dev.tags)) {
      for (const t of dev.tags) {
        counts[t] = (counts[t] || 0) + 1;
      }
    }
  }
  return Object.entries(counts)
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
});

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

const newDevice = ref({
  name: "",
  type: "network" as "network" | "server",
  ip: "10.10.3.1",
  port: 22,
  username: "admin",
  password: "",
  tags: [] as string[],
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
  newDevice.value = {
    name: "",
    type: "network",
    ip: "10.10.3.1",
    port: 22,
    username: "admin",
    password: "",
    tags: [],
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
  newDevice.value = {
    name: dev.name,
    type: dev.category || (dev.device_type === "linux" ? "server" : "network"),
    ip: dev.host,
    port: dev.port,
    username: "admin",
    password: "", // 保持留空，不修改凭据
    tags: Array.isArray(dev.tags) ? [...dev.tags] : [],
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

    if (modalMode.value === "create") {
      const res = await fetch("/api/v1/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: newDevice.value.name.trim(),
          ip_address: newDevice.value.ip,
          port: newDevice.value.port,
          category: newDevice.value.type,
          platform: computedPlatform.value,
          auth_type: "password",
          credential_ref: `secret/devices/${newDevice.value.name.trim()}`,
          credentials: newDevice.value.password.trim() ? {
            username: newDevice.value.username.trim() || "admin",
            password: newDevice.value.password.trim(),
          } : undefined,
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
        category: newDevice.value.type,
        platform: computedPlatform.value,
        extra_metadata: {
          tags: metadataTags,
          collector_template: finalTemplate || null,
        },
      };
      if (newDevice.value.password.trim()) {
        payload.credentials = {
          username: newDevice.value.username.trim() || "admin",
          password: newDevice.value.password.trim(),
        };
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
</script>
