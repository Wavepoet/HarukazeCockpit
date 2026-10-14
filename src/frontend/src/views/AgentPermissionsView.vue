<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto space-y-6">
    <!-- 顶部标题与全局状态 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div class="flex items-center gap-3">
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('perms.title') }}</h1>
        <span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
          {{ t('perms.zeroTrust') }}
        </span>
      </div>

      <!-- Tab 切换按钮 -->
      <div class="flex items-center gap-1.5 p-1 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)]">
        <button
          @click="activeTab = 'ruleGroups'"
          :class="[
            'px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5',
            activeTab === 'ruleGroups'
              ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-sm'
              : 'text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'
          ]"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
          <span>{{ t('perms.tab.ruleGroups') }}</span>
        </button>

        <button
          @click="activeTab = 'deviceGovernance'"
          :class="[
            'px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5',
            activeTab === 'deviceGovernance'
              ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-sm'
              : 'text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'
          ]"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="2" width="20" height="8" rx="2" ry="2"/>
            <rect x="2" y="14" width="20" height="8" rx="2" ry="2"/>
            <line x1="6" y1="6" x2="6.01" y2="6"/>
            <line x1="6" y1="18" x2="6.01" y2="18"/>
          </svg>
          <span>{{ t('perms.tab.deviceGovernance') }}</span>
        </button>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- TAB 1: 规则组与规则库 (Rule Groups & Policy Library)            -->
    <!-- ============================================================== -->
    <div v-if="activeTab === 'ruleGroups'" class="space-y-6">
      <!-- SUBVIEW 1: 创建规则组子页面 (tab1Mode === 'create_group') -->
      <div v-if="tab1Mode === 'create_group'" class="space-y-6">
        <!-- 顶部返回条 -->
        <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)]">
          <div class="flex items-center gap-3">
            <button
              @click="tab1Mode = 'browse'"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] flex items-center gap-1.5 transition-all"
            >
              <span>←</span>
              <span>{{ t('perms.createGroup.backBtn') }}</span>
            </button>
            <div>
              <h2 class="text-base font-bold text-[var(--theme-text-title)]">{{ t('perms.createGroup.title') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)]">{{ t('perms.createGroup.subtitle') }}</p>
            </div>
          </div>
        </div>

        <!-- 创建规则组表单卡片 -->
        <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-6">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- 组名称 -->
            <div class="space-y-1.5">
              <label class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1">
                <span>{{ t('perms.createGroup.nameLabel') }}</span>
                <span class="text-rose-500">*</span>
              </label>
              <input
                v-model="newGroupForm.name"
                @input="handleGroupNameInput"
                type="text"
                :placeholder="t('perms.createGroup.namePlaceholder')"
                class="w-full p-2.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <!-- 组标识 ID -->
            <div class="space-y-1.5">
              <label class="text-xs font-bold text-[var(--theme-text-title)] flex items-center gap-1">
                <span>{{ t('perms.createGroup.idLabel') }}</span>
                <span class="text-rose-500">*</span>
              </label>
              <input
                v-model="newGroupForm.id"
                type="text"
                :placeholder="t('perms.createGroup.idPlaceholder')"
                class="w-full p-2.5 rounded-xl text-xs font-mono bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <!-- 适用类别 -->
            <div class="space-y-1.5">
              <label class="text-xs font-bold text-[var(--theme-text-title)]">
                {{ t('perms.createGroup.categoryLabel') }}
              </label>
              <select
                v-model="newGroupForm.target_category"
                class="w-full p-2.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="all">{{ t('perms.createGroup.categoryAll') }}</option>
                <option value="server">{{ t('perms.createGroup.categoryServer') }}</option>
                <option value="network">{{ t('perms.createGroup.categoryNetwork') }}</option>
              </select>
            </div>

            <!-- 描述说明 -->
            <div class="space-y-1.5">
              <label class="text-xs font-bold text-[var(--theme-text-title)]">
                {{ t('perms.createGroup.descLabel') }}
              </label>
              <input
                v-model="newGroupForm.description"
                type="text"
                :placeholder="t('perms.createGroup.descPlaceholder')"
                class="w-full p-2.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              />
            </div>
          </div>

          <!-- 规则勾选区域 -->
          <div class="space-y-3 pt-4 border-t border-[var(--theme-border)]">
            <div class="flex items-center justify-between">
              <div>
                <h3 class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('perms.createGroup.rulesSection') }}</h3>
                <span class="text-[11px] text-[var(--theme-primary)] font-semibold">
                  {{ t('perms.createGroup.rulesSelected', { count: newGroupSelectedRuleIds.length }) }}
                </span>
              </div>
              <div class="flex items-center gap-2">
                <input
                  v-model="groupRuleSearchKeyword"
                  type="text"
                  :placeholder="t('perms.createGroup.searchPlaceholder')"
                  class="px-3 py-1 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
                />
                <button
                  type="button"
                  @click="toggleSelectAllGroupRules"
                  class="px-2.5 py-1 rounded-xl text-xs font-semibold bg-[var(--theme-border-subtle)] hover:bg-[var(--theme-border)] text-[var(--theme-text-title)]"
                >
                  {{ isAllGroupRulesSelected ? t('perms.createGroup.deselectAll') : t('perms.createGroup.selectAll') }}
                </button>
              </div>
            </div>

            <!-- 规则多选列表 -->
            <div class="max-h-72 overflow-y-auto border border-[var(--theme-border)] rounded-xl divide-y divide-[var(--theme-border)]">
              <div
                v-for="r in selectableRulesForNewGroup"
                :key="r.rule_id"
                @click="toggleGroupRuleSelection(r.rule_id)"
                class="p-2.5 hover:bg-[var(--theme-border-subtle)] flex items-center justify-between gap-3 text-xs cursor-pointer transition-colors"
              >
                <div class="flex items-center gap-3">
                  <input
                    type="checkbox"
                    :checked="newGroupSelectedRuleIds.includes(r.rule_id)"
                    @click.stop="toggleGroupRuleSelection(r.rule_id)"
                    class="rounded border-[var(--theme-border)] text-[var(--theme-primary)] focus:ring-0"
                  />
                  <div>
                    <div class="flex items-center gap-2">
                      <span class="font-mono font-bold text-[var(--theme-text-title)]">{{ r.rule_id }}</span>
                      <span class="font-semibold text-[var(--theme-text-body)]">{{ r.description }}</span>
                    </div>
                    <div class="font-mono text-[10px] text-[var(--theme-text-muted)] truncate max-w-md">
                      {{ r.pattern }}
                    </div>
                  </div>
                </div>
                <div class="flex items-center gap-2 flex-shrink-0">
                  <span
                    :class="[
                      'px-2 py-0.5 rounded text-[10px] font-bold font-mono',
                      r.action === 'BLOCK' ? 'bg-rose-500/10 text-rose-500' :
                      r.action === 'REQUIRE_APPROVAL' ? 'bg-amber-500/10 text-amber-500' :
                      'bg-emerald-500/10 text-emerald-500'
                    ]"
                  >
                    {{ r.action }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 保存与取消按钮 -->
          <div class="flex items-center justify-end gap-3 pt-4 border-t border-[var(--theme-border)]">
            <button
              type="button"
              @click="tab1Mode = 'browse'"
              class="px-4 py-2 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)]"
            >
              {{ t('perms.modal.cancel') }}
            </button>
            <button
              type="button"
              @click="submitCreateGroup"
              :disabled="savingGroup || !newGroupForm.name.trim()"
              class="px-5 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm disabled:opacity-50 flex items-center gap-1.5"
            >
              <span v-if="savingGroup" class="animate-spin text-xs">◌</span>
              <span>{{ t('perms.createGroup.saveBtn') }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- SUBVIEW 2: 浏览与查看规则组 (tab1Mode === 'browse') -->
      <div v-else class="space-y-6">
        <!-- 1.1 安全规则组模块选择器 (Security Rule Group Selector Module) -->
        <div class="p-5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <span class="text-[11px] font-bold uppercase tracking-wider text-[var(--theme-text-muted)]">
                {{ t('perms.selector.label') }}
              </span>
              <div class="flex items-center gap-2 mt-1">
                <h2 class="text-base font-extrabold text-[var(--theme-text-title)]">
                  {{ activeGroup?.name || t('perms.selector.selectPrompt') }}
                </h2>
                <span
                  v-if="activeGroup"
                  :class="[
                    'px-2 py-0.5 rounded text-[10px] font-semibold border',
                    activeGroup.is_builtin
                      ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border-[var(--theme-primary-border)]'
                      : 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20'
                  ]"
                >
                  {{ activeGroup.is_builtin ? t('perms.groups.builtin') : t('perms.groups.custom') }}
                </span>
                <span v-if="activeGroup" class="px-2 py-0.5 rounded text-[10px] font-mono text-[var(--theme-text-muted)] bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)]">
                  ID: {{ activeGroup.id }}
                </span>
              </div>
            </div>

            <!-- 下拉展开/切换按钮 -->
            <div class="relative">
              <button
                @click="groupDropdownOpen = !groupDropdownOpen"
                class="px-4 py-2 rounded-xl text-xs font-bold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] flex items-center gap-2 shadow-sm transition-all"
              >
                <span>{{ t('perms.selector.switchGroup') }}</span>
                <svg
                  class="w-3.5 h-3.5 transition-transform duration-200"
                  :class="groupDropdownOpen ? 'rotate-180' : ''"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <polyline points="6 9 12 15 18 9"></polyline>
                </svg>
              </button>

              <!-- 下拉浮层面板 -->
              <div
                v-if="groupDropdownOpen"
                class="absolute right-0 mt-2 w-80 max-h-[28rem] overflow-y-auto rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl z-30 py-2 animate-in fade-in zoom-in-95 duration-100"
              >
                <!-- 内置安全组列表 -->
                <div class="px-3 py-1.5 text-[10px] font-bold text-[var(--theme-text-muted)] uppercase tracking-wider">
                  {{ t('perms.selector.builtinSection') }}
                </div>
                <div class="space-y-0.5 px-1.5">
                  <div
                    v-for="grp in builtinGroups"
                    :key="grp.id"
                    @click="selectActiveGroup(grp.id)"
                    :class="[
                      'px-3 py-2 rounded-xl text-xs flex items-center justify-between cursor-pointer transition-colors',
                      activeGroupId === grp.id
                        ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold'
                        : 'hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)]'
                    ]"
                  >
                    <div class="flex items-center gap-2">
                      <span class="w-1.5 h-1.5 rounded-full" :class="activeGroupId === grp.id ? 'bg-[var(--theme-primary)]' : 'bg-zinc-400'"></span>
                      <span>{{ grp.name }}</span>
                    </div>
                    <span class="text-[10px] font-mono opacity-80">
                      {{ t('perms.groups.ruleCount', { count: grp.rule_ids.length }) }}
                    </span>
                  </div>
                </div>

                <!-- 分割线 -->
                <div class="my-2 border-t border-[var(--theme-border)]"></div>

                <!-- 自定义安全组列表 -->
                <div class="px-3 py-1.5 text-[10px] font-bold text-[var(--theme-text-muted)] uppercase tracking-wider">
                  {{ t('perms.selector.customSection') }}
                </div>
                <div class="space-y-0.5 px-1.5">
                  <div
                    v-if="customGroups.length === 0"
                    class="px-3 py-2 text-xs text-[var(--theme-text-muted)] italic"
                  >
                    {{ t('perms.selector.noCustom') }}
                  </div>
                  <div
                    v-for="grp in customGroups"
                    :key="grp.id"
                    @click="selectActiveGroup(grp.id)"
                    :class="[
                      'px-3 py-2 rounded-xl text-xs flex items-center justify-between cursor-pointer transition-colors group',
                      activeGroupId === grp.id
                        ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold'
                        : 'hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)]'
                    ]"
                  >
                    <div class="flex items-center gap-2 truncate pr-2">
                      <span class="w-1.5 h-1.5 rounded-full" :class="activeGroupId === grp.id ? 'bg-[var(--theme-primary)]' : 'bg-emerald-400'"></span>
                      <span class="truncate">{{ grp.name }}</span>
                    </div>
                    <div class="flex items-center gap-2 flex-shrink-0">
                      <span class="text-[10px] font-mono opacity-80">{{ grp.rule_ids.length }} 规则</span>
                      <button
                        @click.stop="handleDeleteGroup(grp)"
                        class="p-1 text-zinc-400 hover:text-rose-500 rounded opacity-0 group-hover:opacity-100 transition-opacity"
                        title="删除该自定义安全组"
                      >
                        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                          <polyline points="3 6 5 6 21 6"></polyline>
                          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                      </button>
                    </div>
                  </div>
                </div>

                <!-- 底部创建安全规则组条目 -->
                <div class="mt-2 pt-2 border-t border-[var(--theme-border)] px-1.5">
                  <button
                    @click="goToCreateGroup"
                    class="w-full px-3 py-2.5 rounded-xl text-xs font-bold text-[var(--theme-primary)] bg-[var(--theme-primary-bg)] hover:bg-[var(--theme-primary)] hover:text-white transition-all flex items-center justify-center gap-1.5"
                  >
                    <span>{{ t('perms.selector.createBtn') }}</span>
                    <span>→</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- 激活安全组元信息与快捷操作 -->
          <div v-if="activeGroup" class="p-4 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
            <div class="space-y-1">
              <p class="text-[var(--theme-text-muted)] leading-relaxed">
                {{ activeGroup.description || '暂无描述' }}
              </p>
              <div class="flex flex-wrap items-center gap-3 pt-1 text-[11px] text-[var(--theme-text-muted)]">
                <span>{{ t('perms.selector.rulesInGroup', { count: activeGroup.rule_ids.length }) }}</span>
                <span>•</span>
                <span>{{ t('perms.selector.boundDevices', { count: activeGroupBoundDeviceCount }) }}</span>
                <span>•</span>
                <span>适用类别: <span class="font-mono text-[var(--theme-text-title)]">{{ activeGroup.target_category }}</span></span>
              </div>
            </div>

            <!-- 操作按钮 -->
            <div class="flex items-center gap-2 flex-shrink-0">
              <button
                v-if="!activeGroup.is_builtin"
                @click="handleDeleteGroup(activeGroup)"
                class="px-3 py-1.5 rounded-xl text-xs font-semibold text-rose-500 border border-rose-500/20 bg-rose-500/5 hover:bg-rose-500/10 transition-colors"
              >
                {{ t('perms.selector.deleteGroupBtn') }}
              </button>
              <span v-else class="text-[11px] text-[var(--theme-text-muted)] italic">
                {{ t('perms.selector.builtinProtected') }}
              </span>
            </div>
          </div>
        </div>

        <!-- 1.2 安全规则总库与过滤器 (Security Rule Registry Table) -->
        <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
          <!-- 表格工具栏 -->
          <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-[var(--theme-border)]">
            <div class="flex items-center gap-3 flex-wrap">
              <div>
                <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('perms.rules.title') }}</h2>
                <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                  显示 {{ filteredRules.length }} 条安全拦截规则 (支持热重载)
                </p>
              </div>

              <!-- 组内规则 vs 全部规则 切换胶囊 -->
              <div class="flex items-center gap-1 p-0.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)]">
                <button
                  @click="ruleScopeMode = 'group'"
                  :class="[
                    'px-2.5 py-1 rounded-lg text-xs font-semibold transition-all',
                    ruleScopeMode === 'group'
                      ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-xs'
                      : 'text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'
                  ]"
                >
                  {{ t('perms.selector.currentGroupRules', { count: activeGroup?.rule_ids.length || 0 }) }}
                </button>
                <button
                  @click="ruleScopeMode = 'all'"
                  :class="[
                    'px-2.5 py-1 rounded-lg text-xs font-semibold transition-all',
                    ruleScopeMode === 'all'
                      ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] shadow-xs'
                      : 'text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'
                  ]"
                >
                  {{ t('perms.selector.allRules', { count: ruleStore.rules.length }) }}
                </button>
              </div>
            </div>

          <div class="flex flex-wrap items-center gap-2">
            <!-- 导出/导入 YAML 按钮 -->
            <button
              @click="handleSyncYaml('db_to_yaml')"
              :disabled="syncing"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
            >
              <span>{{ t('perms.rules.syncDbToYaml') }}</span>
            </button>
            <button
              @click="handleSyncYaml('yaml_to_db')"
              :disabled="syncing"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-all flex items-center gap-1.5"
            >
              <span>{{ t('perms.rules.syncYamlToDb') }}</span>
            </button>

            <!-- 新增自定义规则按钮 -->
            <button
              @click="openAddRuleModal()"
              class="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm flex items-center gap-1.5 transition-all"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <line x1="12" y1="5" x2="12" y2="19"></line>
                <line x1="5" y1="12" x2="19" y2="12"></line>
              </svg>
              <span>{{ t('perms.rules.addRule') }}</span>
            </button>
          </div>
        </div>

        <!-- 过滤条件 -->
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
          <!-- 搜索输入框 -->
          <div class="relative flex-1 max-w-md">
            <span class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--theme-text-muted)]">
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="11" cy="11" r="8"></circle>
                <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
              </svg>
            </span>
            <input
              v-model="searchKeyword"
              type="text"
              :placeholder="t('perms.rules.searchPlaceholder')"
              class="w-full pl-9 pr-8 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] placeholder-[var(--theme-text-muted)] focus:outline-none focus:border-[var(--theme-primary)] transition-colors"
            />
            <button
              v-if="searchKeyword"
              @click="searchKeyword = ''"
              class="absolute inset-y-0 right-0 pr-2.5 flex items-center text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]"
            >
              ×
            </button>
          </div>

          <!-- 类别与动作下拉筛选 -->
          <div class="flex items-center gap-2">
            <select
              v-model="filterCategory"
              class="px-2.5 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
            >
              <option value="all">{{ t('perms.rules.filterCategory') }}: {{ t('perms.rules.all') }}</option>
              <option value="command">命令级 (command)</option>
              <option value="code">代码审计 (code)</option>
            </select>

            <select
              v-model="filterAction"
              class="px-2.5 py-1.5 rounded-xl text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
            >
              <option value="all">{{ t('perms.rules.filterAction') }}: {{ t('perms.rules.all') }}</option>
              <option value="ALLOW">白名单 (ALLOW)</option>
              <option value="REQUIRE_APPROVAL">审批 (REQUIRE_APPROVAL)</option>
              <option value="BLOCK">阻断 (BLOCK)</option>
            </select>
          </div>
        </div>

        <!-- 规则列表表格 -->
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">{{ t('perms.rules.thId') }}</th>
                <th class="py-3 px-3">{{ t('perms.rules.thName') }}</th>
                <th class="py-3 px-3">{{ t('perms.rules.thCategory') }}</th>
                <th class="py-3 px-3">{{ t('perms.rules.thPattern') }}</th>
                <th class="py-3 px-3">{{ t('perms.rules.thAction') }}</th>
                <th class="py-3 px-3">{{ t('perms.rules.thRisk') }}</th>
                <th class="py-3 px-3 text-center">{{ t('perms.rules.thStatus') }}</th>
                <th class="py-3 px-3 text-right">{{ t('perms.rules.thActions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr v-if="filteredRules.length === 0">
                <td colspan="8" class="py-8 text-center text-xs text-[var(--theme-text-muted)]">
                  {{ t('perms.selector.emptyRules') }}
                </td>
              </tr>
              <tr
                v-else
                v-for="rule in filteredRules"
                :key="rule.rule_id || rule.id"
                class="hover:bg-[var(--theme-border-subtle)]/40 transition-colors"
              >
                <!-- 规则 ID -->
                <td class="py-3.5 px-3">
                  <span class="font-mono font-bold text-[var(--theme-text-title)] bg-[var(--theme-bg-card-secondary)] px-2 py-0.5 rounded border border-[var(--theme-border)]">
                    {{ rule.rule_id }}
                  </span>
                </td>

                <!-- 名称与描述 -->
                <td class="py-3.5 px-3 max-w-xs">
                  <div class="font-bold text-[var(--theme-text-title)] truncate">{{ rule.description || rule.rule_id }}</div>
                </td>

                <!-- 类别 / 平台 -->
                <td class="py-3.5 px-3">
                  <div class="flex items-center gap-1.5">
                    <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] font-semibold">
                      {{ rule.rule_type }}
                    </span>
                    <span class="px-2 py-0.5 rounded text-[10px] bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] font-semibold">
                      {{ rule.device_type }}
                    </span>
                  </div>
                </td>

                <!-- 匹配模式 -->
                <td class="py-3.5 px-3 max-w-xs">
                  <code class="px-2 py-0.5 rounded text-[11px] font-mono bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-title)] border border-[var(--theme-border)] truncate block">
                    {{ rule.pattern }}
                  </code>
                </td>

                <!-- 处置动作 -->
                <td class="py-3.5 px-3">
                  <span
                    :class="[
                      'px-2 py-0.5 rounded-full text-[10px] font-bold inline-flex items-center gap-1',
                      rule.action === 'BLOCK'
                        ? 'bg-rose-500/10 text-rose-500 border border-rose-500/20'
                        : rule.action === 'REQUIRE_APPROVAL'
                        ? 'bg-amber-500/10 text-amber-500 border border-amber-500/20'
                        : 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20'
                    ]"
                  >
                    <span class="w-1.5 h-1.5 rounded-full" :class="rule.action === 'BLOCK' ? 'bg-rose-500' : rule.action === 'REQUIRE_APPROVAL' ? 'bg-amber-500' : 'bg-emerald-500'"></span>
                    {{ rule.action }}
                  </span>
                </td>

                <!-- 风险等级 -->
                <td class="py-3.5 px-3">
                  <span
                    :class="[
                      'text-[10px] font-bold px-1.5 py-0.5 rounded',
                      rule.risk_level === 'CRITICAL' ? 'text-rose-500 bg-rose-500/10' :
                      rule.risk_level === 'HIGH' ? 'text-orange-500 bg-orange-500/10' :
                      rule.risk_level === 'MEDIUM' ? 'text-amber-500 bg-amber-500/10' :
                      'text-emerald-500 bg-emerald-500/10'
                    ]"
                  >
                    {{ rule.risk_level }}
                  </span>
                </td>

                <!-- 状态开关 -->
                <td class="py-3.5 px-3 text-center">
                  <button
                    @click="handleToggleRule(rule)"
                    :class="[
                      'w-8 h-4 rounded-full transition-colors relative inline-block p-0.5',
                      rule.enabled ? 'bg-[var(--theme-primary)]' : 'bg-[var(--theme-border)]'
                    ]"
                  >
                    <span
                      :class="[
                        'w-3 h-3 rounded-full bg-white block transition-transform',
                        rule.enabled ? 'translate-x-4' : 'translate-x-0'
                      ]"
                    ></span>
                  </button>
                </td>

                <!-- 操作按钮 -->
                <td class="py-3.5 px-3 text-right">
                  <div class="inline-flex items-center gap-1.5">
                    <button
                      @click="openEditRuleModal(rule)"
                      class="px-2 py-1 rounded text-[11px] text-[var(--theme-text-muted)] hover:text-[var(--theme-primary)] hover:bg-[var(--theme-border-subtle)]"
                    >
                      {{ t('perms.actions.edit') }}
                    </button>
                    <button
                      @click="handleDeleteRule(rule)"
                      class="px-2 py-1 rounded text-[11px] text-rose-500 hover:bg-rose-500/10"
                    >
                      {{ t('perms.actions.delete') }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

    <!-- ============================================================== -->
    <!-- TAB 2: 设备规则治理与个性化 (Device Governance & Overrides)     -->
    <!-- ============================================================== -->
    <div v-else-if="activeTab === 'deviceGovernance'" class="space-y-6">
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <!-- 治理说明 -->
        <div class="border-b border-[var(--theme-border)] pb-3 flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('perms.devGov.title') }}</h2>
            <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
              {{ t('perms.devGov.subtitle') }}
            </p>
          </div>
          <div class="text-[11px] px-3 py-1 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-muted)] flex items-center gap-2">
            <span>{{ t('perms.priorityHint') }}</span>
          </div>
        </div>

        <!-- 设备列表与组绑定表格 -->
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-[var(--theme-border)] text-[var(--theme-text-muted)] font-semibold">
                <th class="py-3 px-3">{{ t('perms.devGov.thDevice') }}</th>
                <th class="py-3 px-3">{{ t('perms.devGov.thType') }}</th>
                <th class="py-3 px-3">{{ t('perms.devGov.thGroups') }}</th>
                <th class="py-3 px-3">{{ t('perms.devGov.thExtraCount') }}</th>
                <th class="py-3 px-3 text-right">{{ t('perms.devGov.thActions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-[var(--theme-border-subtle)]">
              <tr v-if="deviceStore.devices.length === 0">
                <td colspan="5" class="py-8 text-center text-xs text-[var(--theme-text-muted)]">
                  {{ t('perms.emptyDesc') }}
                </td>
              </tr>
              <tr
                v-else
                v-for="dev in deviceStore.devices"
                :key="dev.id"
                class="hover:bg-[var(--theme-border-subtle)]/40 transition-colors"
              >
                <!-- 设备名与 IP -->
                <td class="py-3.5 px-3">
                  <div class="font-bold text-[var(--theme-text-title)]">{{ dev.name }}</div>
                  <div class="text-[10px] text-[var(--theme-text-muted)] font-mono">{{ dev.host }}:{{ dev.port }}</div>
                </td>

                <!-- 平台与类型 -->
                <td class="py-3.5 px-3">
                  <span class="warm-tag warm-tag-neutral">{{ dev.device_type }}</span>
                </td>

                <!-- 绑定规则组多选标签 -->
                <td class="py-3.5 px-3">
                  <div class="flex flex-wrap items-center gap-1.5 max-w-md">
                    <span
                      v-for="grpId in (dev.rule_groups || [])"
                      :key="grpId"
                      class="px-2 py-0.5 rounded-lg text-[10px] font-bold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)] inline-flex items-center gap-1"
                    >
                      <span>{{ getGroupName(grpId) }}</span>
                      <button
                        @click="handleRemoveDeviceGroup(dev, grpId)"
                        class="hover:opacity-75 text-[11px] font-bold"
                        title="解绑规则组"
                      >
                        ×
                      </button>
                    </span>

                    <!-- 添加规则组下拉选择 -->
                    <select
                      @change="(e) => handleAddDeviceGroup(dev, (e.target as HTMLSelectElement).value)"
                      class="px-2 py-0.5 rounded-lg text-[10px] bg-[var(--theme-bg-card-secondary)] border border-dashed border-[var(--theme-border)] text-[var(--theme-text-muted)] hover:border-[var(--theme-primary)] focus:outline-none"
                    >
                      <option value="">{{ t('perms.devGov.assignGroup') }}</option>
                      <option
                        v-for="g in ruleStore.ruleGroups"
                        :key="g.id"
                        :value="g.id"
                        :disabled="(dev.rule_groups || []).includes(g.id)"
                      >
                        {{ g.name }}
                      </option>
                    </select>
                  </div>
                </td>

                <!-- 单机私有规则计数 -->
                <td class="py-3.5 px-3">
                  <span
                    :class="[
                      'px-2 py-0.5 rounded text-[10px] font-semibold',
                      (dev.extra_rules && dev.extra_rules.length > 0)
                        ? 'bg-amber-500/10 text-amber-500 border border-amber-500/20'
                        : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]'
                    ]"
                  >
                    {{ t('perms.devGov.extraRuleBtn', { count: (dev.extra_rules || []).length }) }}
                  </span>
                </td>

                <!-- 打开单机私有规则配置 -->
                <td class="py-3.5 px-3 text-right">
                  <button
                    @click="openDeviceExtraRulesModal(dev)"
                    class="px-3 py-1.5 rounded-xl text-xs font-bold bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] hover:border-[var(--theme-primary)] text-[var(--theme-text-title)] hover:text-[var(--theme-primary)] transition-all inline-flex items-center gap-1.5"
                  >
                    <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <circle cx="12" cy="12" r="3"></circle>
                      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
                    </svg>
                    <span>{{ t('perms.configureHostOverride') }}</span>
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- 模态框 1: 新增/编辑自定义规则模态框 (Add/Edit Custom Rule Modal) -->
    <!-- ============================================================== -->
    <div
      v-if="ruleModalOpen"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
      @click.self="ruleModalOpen = false"
    >
      <div class="w-full max-w-lg rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between pb-3 border-b border-[var(--theme-border)]">
          <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
            {{ isEditingRule ? t('perms.modal.editTitle') : t('perms.modal.addTitle') }}
          </h3>
          <button @click="ruleModalOpen = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]">×</button>
        </div>

        <form @submit.prevent="submitRuleForm" class="space-y-4 text-xs">
          <!-- 规则 ID -->
          <div class="space-y-1">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.ruleId') }}</label>
            <input
              v-model="ruleForm.rule_id"
              :disabled="isEditingRule"
              required
              :placeholder="t('perms.modal.ruleIdPlaceholder')"
              class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] font-mono disabled:opacity-60 focus:outline-none focus:border-[var(--theme-primary)]"
            />
          </div>

          <!-- 规则名称 -->
          <div class="space-y-1">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.ruleName') }}</label>
            <input
              v-model="ruleForm.name"
              required
              :placeholder="t('perms.modal.ruleNamePlaceholder')"
              class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
            />
          </div>

          <!-- 拦截层级与适用平台 -->
          <div class="grid grid-cols-2 gap-3">
            <div class="space-y-1">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.category') }}</label>
              <select
                v-model="ruleForm.category"
                class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="command">{{ t('perms.modal.categoryCommand') }}</option>
                <option value="code">{{ t('perms.modal.categoryCode') }}</option>
              </select>
            </div>

            <div class="space-y-1">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.platform') }}</label>
              <select
                v-model="ruleForm.platform"
                class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="all">全平台通用 (all)</option>
                <option value="linux">Linux 服务器主机</option>
                <option value="network">通用网络设备</option>
                <option value="cisco_ios">Cisco IOS</option>
                <option value="huawei_vrp">Huawei VRP</option>
                <option value="arista_eos">Arista EOS</option>
              </select>
            </div>
          </div>

          <!-- 匹配正则表达式 -->
          <div class="space-y-1">
            <div class="flex items-center justify-between">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.pattern') }}</label>
              <span v-if="patternRegexError" class="text-rose-500 text-[11px]">{{ patternRegexError }}</span>
            </div>
            <input
              v-model="ruleForm.pattern"
              @input="validatePatternRegex"
              required
              :placeholder="t('perms.modal.patternPlaceholder')"
              class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] font-mono focus:outline-none focus:border-[var(--theme-primary)]"
            />
            <p class="text-[11px] text-[var(--theme-text-muted)]">
              {{ t('perms.modal.patternHelp') }}
            </p>
          </div>

          <!-- 处置动作与风险等级 -->
          <div class="grid grid-cols-2 gap-3">
            <div class="space-y-1">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.action') }}</label>
              <select
                v-model="ruleForm.action"
                class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="BLOCK">{{ t('perms.modal.actionBlock') }}</option>
                <option value="REQUIRE_APPROVAL">{{ t('perms.modal.actionApproval') }}</option>
                <option value="ALLOW">{{ t('perms.modal.actionAllow') }}</option>
              </select>
            </div>

            <div class="space-y-1">
              <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.risk') }}</label>
              <select
                v-model="ruleForm.risk_level"
                class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="CRITICAL">严重 (CRITICAL)</option>
                <option value="HIGH">高危 (HIGH)</option>
                <option value="MEDIUM">中度 (MEDIUM)</option>
                <option value="LOW">低危 (LOW)</option>
              </select>
            </div>
          </div>

          <!-- 原因说明 -->
          <div class="space-y-1">
            <label class="font-semibold text-[var(--theme-text-title)]">{{ t('perms.modal.reason') }}</label>
            <textarea
              v-model="ruleForm.description"
              rows="2"
              :placeholder="t('perms.modal.reasonPlaceholder')"
              class="w-full p-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
            ></textarea>
          </div>

          <!-- 启用开关 -->
          <div class="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="ruleEnabled"
              v-model="ruleForm.enabled"
              class="rounded border-[var(--theme-border)]"
            />
            <label for="ruleEnabled" class="text-xs text-[var(--theme-text-title)] font-semibold">
              {{ t('perms.modal.enabled') }}
            </label>
          </div>

          <!-- 底部按钮 -->
          <div class="flex items-center justify-end gap-2 pt-3 border-t border-[var(--theme-border)]">
            <button
              type="button"
              @click="ruleModalOpen = false"
              class="px-4 py-2 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)]"
            >
              {{ t('perms.modal.cancel') }}
            </button>
            <button
              type="submit"
              :disabled="savingRule || Boolean(patternRegexError)"
              class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm disabled:opacity-50"
            >
              <span v-if="savingRule" class="animate-spin text-xs">◌</span>
              <span>{{ t('perms.modal.save') }}</span>
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- 模态框 2: 设备单机私有规则覆盖 (Device Extra Rules Modal)       -->
    <!-- ============================================================== -->
    <div
      v-if="deviceExtraModalOpen && currentExtraDevice"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
      @click.self="deviceExtraModalOpen = false"
    >
      <div class="w-full max-w-2xl rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between pb-3 border-b border-[var(--theme-border)]">
          <div>
            <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
              {{ t('perms.extraModal.title', { name: currentExtraDevice.name }) }}
            </h3>
            <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
              {{ t('perms.extraModal.desc') }}
            </p>
          </div>
          <button @click="deviceExtraModalOpen = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]">×</button>
        </div>

        <!-- 当前私有规则列表 -->
        <div class="space-y-3">
          <div v-if="deviceExtraRulesList.length === 0" class="p-6 text-center text-xs text-[var(--theme-text-muted)] rounded-xl bg-[var(--theme-bg-card-secondary)] border border-dashed border-[var(--theme-border)]">
            {{ t('perms.extraModal.noRules') }}
          </div>

          <div
            v-for="(er, idx) in deviceExtraRulesList"
            :key="er.id || idx"
            class="p-3 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] flex items-start justify-between gap-3 text-xs"
          >
            <div class="space-y-1 flex-1">
              <div class="flex items-center gap-2">
                <span class="font-bold text-[var(--theme-text-title)]">{{ er.name }}</span>
                <span
                  :class="[
                    'px-2 py-0.5 rounded-full text-[10px] font-bold',
                    er.action === 'BLOCK' ? 'bg-rose-500/10 text-rose-500' :
                    er.action === 'REQUIRE_APPROVAL' ? 'bg-amber-500/10 text-amber-500' :
                    'bg-emerald-500/10 text-emerald-500'
                  ]"
                >
                  {{ er.action }}
                </span>
                <span class="text-[10px] text-[var(--theme-text-muted)] font-mono">ID: {{ er.id }}</span>
              </div>
              <div class="font-mono text-[11px] text-[var(--theme-text-title)] bg-[var(--theme-bg-card)] px-2 py-0.5 rounded border border-[var(--theme-border)] inline-block">
                {{ er.pattern }}
              </div>
              <p v-if="er.reason" class="text-[11px] text-[var(--theme-text-muted)]">
                {{ er.reason }}
              </p>
            </div>

            <button
              @click="removeExtraRule(idx)"
              class="text-rose-500 hover:text-rose-600 p-1 rounded"
              title="删除该私有规则"
            >
              ×
            </button>
          </div>
        </div>

        <!-- 添加单机私有规则子表单 -->
        <div class="p-4 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] space-y-3">
          <h4 class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('perms.extraModal.addBtn') }}</h4>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <input
              v-model="newExtraRule.name"
              placeholder="规则名称，例如：禁止停止关键守护进程"
              class="p-2 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
            />
            <input
              v-model="newExtraRule.pattern"
              placeholder="正则匹配模式，如：^systemctl\\s+stop\\s+daemon"
              class="p-2 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] font-mono focus:outline-none"
            />
            <select
              v-model="newExtraRule.action"
              class="p-2 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
            >
              <option value="BLOCK">严禁执行 (BLOCK)</option>
              <option value="REQUIRE_APPROVAL">人工审批 (REQUIRE_APPROVAL)</option>
              <option value="ALLOW">单机放行 (ALLOW)</option>
            </select>
            <select
              v-model="newExtraRule.risk_level"
              class="p-2 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] focus:outline-none"
            >
              <option value="CRITICAL">严重 (CRITICAL)</option>
              <option value="HIGH">高危 (HIGH)</option>
              <option value="MEDIUM">中度 (MEDIUM)</option>
              <option value="LOW">低危 (LOW)</option>
            </select>
          </div>
          <input
            v-model="newExtraRule.reason"
            placeholder="原因说明，例如：生产环境核心业务模块禁止直接停止"
            class="w-full p-2 rounded-xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] text-xs focus:outline-none"
          />
          <div class="flex justify-end">
            <button
              @click="addExtraRuleToList"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold bg-[var(--theme-border-subtle)] hover:bg-[var(--theme-border)] text-[var(--theme-text-title)] transition-all"
            >
              + 添加到私有规则清单
            </button>
          </div>
        </div>

        <!-- 底部保存并关闭 -->
        <div class="flex items-center justify-end gap-2 pt-3 border-t border-[var(--theme-border)]">
          <button
            @click="saveDeviceExtraRules"
            :disabled="savingDeviceExtra"
            class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-sm disabled:opacity-50"
          >
            <span v-if="savingDeviceExtra" class="animate-spin text-xs">◌</span>
            <span>{{ t('perms.extraModal.saveClose') }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- 浮动操作反馈 Toast -->
    <div
      v-if="toastMessage"
      class="fixed bottom-6 right-6 z-50 flex items-center gap-2 px-4 py-2.5 rounded-2xl shadow-xl border text-xs font-bold transition-all bg-[var(--theme-primary-bg)] border-[var(--theme-primary-border)] text-[var(--theme-primary)]"
    >
      <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)] animate-ping"></span>
      <span>{{ toastMessage }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useDeviceStore } from "../stores/deviceStore";
import { useRuleStore } from "../stores/ruleStore";
import { useI18n } from "../i18n";
import type { DeviceExtraRuleItem, DeviceItem, RuleGroupItem, SecurityRuleItem } from "../types/models";

const deviceStore = useDeviceStore();
const ruleStore = useRuleStore();
const { t } = useI18n();

// Tab 状态
const activeTab = ref<"ruleGroups" | "deviceGovernance">("ruleGroups");

// Tab 1 模式: 浏览安全组 vs 创建安全组
const tab1Mode = ref<"browse" | "create_group">("browse");
const groupDropdownOpen = ref(false);
const activeGroupId = ref<string>("linux_baseline");
const ruleScopeMode = ref<"group" | "all">("group");

// 搜索与过滤
const searchKeyword = ref("");
const filterCategory = ref("all");
const filterAction = ref("all");

// 异步操作状态
const syncing = ref(false);
const savingRule = ref(false);
const savingDeviceExtra = ref(false);

// Toast 状态
const toastMessage = ref("");
let toastTimer: number | null = null;
function showToast(msg: string) {
  toastMessage.value = msg;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toastMessage.value = "";
  }, 2500);
}

// -------------------------------------------------------------
// 1. 规则组切换、统计与删除
// -------------------------------------------------------------
const activeGroup = computed<RuleGroupItem | null>(() => {
  if (ruleStore.ruleGroups.length === 0) return null;
  return ruleStore.ruleGroups.find((g) => g.id === activeGroupId.value) || ruleStore.ruleGroups[0] || null;
});

const builtinGroups = computed(() => ruleStore.ruleGroups.filter((g) => g.is_builtin));
const customGroups = computed(() => ruleStore.ruleGroups.filter((g) => !g.is_builtin));

const activeGroupBoundDeviceCount = computed(() => {
  if (!activeGroupId.value) return 0;
  return deviceStore.devices.filter((d) => {
    const meta = (d as any).extra_metadata || {};
    const groups = meta.rule_groups;
    return Array.isArray(groups) && groups.includes(activeGroupId.value);
  }).length;
});

function selectActiveGroup(groupId: string) {
  activeGroupId.value = groupId;
  groupDropdownOpen.value = false;
}

function goToCreateGroup() {
  groupDropdownOpen.value = false;
  newGroupForm.value = {
    name: "",
    id: `group_${Date.now().toString(36)}`,
    target_category: "all",
    description: "",
  };
  newGroupSelectedRuleIds.value = [];
  groupRuleSearchKeyword.value = "";
  tab1Mode.value = "create_group";
}

async function handleDeleteGroup(grp: RuleGroupItem) {
  if (grp.is_builtin) return;
  if (!confirm(t("perms.selector.deleteGroupConfirm", { name: grp.name }))) return;
  try {
    await ruleStore.deleteRuleGroup(grp.id);
    showToast(t("perms.createGroup.deleteSuccessToast"));
    if (activeGroupId.value === grp.id) {
      activeGroupId.value = ruleStore.ruleGroups[0]?.id || "linux_baseline";
    }
    await deviceStore.fetchDevices();
  } catch (err: any) {
    showToast(`删除失败: ${err.message}`);
  }
}

// -------------------------------------------------------------
// 2. 创建规则组表单逻辑
// -------------------------------------------------------------
const newGroupForm = ref<{
  name: string;
  id: string;
  target_category: string;
  description: string;
}>({
  name: "",
  id: "",
  target_category: "all",
  description: "",
});

const newGroupSelectedRuleIds = ref<string[]>([]);
const groupRuleSearchKeyword = ref("");
const savingGroup = ref(false);

function handleGroupNameInput() {
  if (!newGroupForm.value.id || newGroupForm.value.id.startsWith("group_")) {
    const slug = newGroupForm.value.name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "");
    if (slug) {
      newGroupForm.value.id = slug;
    }
  }
}

const selectableRulesForNewGroup = computed(() => {
  const kw = groupRuleSearchKeyword.value.trim().toLowerCase();
  return ruleStore.rules.filter((r) => {
    if (!kw) return true;
    return (
      (r.rule_id || "").toLowerCase().includes(kw) ||
      (r.description || "").toLowerCase().includes(kw) ||
      (r.pattern || "").toLowerCase().includes(kw)
    );
  });
});

const isAllGroupRulesSelected = computed(() => {
  if (selectableRulesForNewGroup.value.length === 0) return false;
  return selectableRulesForNewGroup.value.every((r) =>
    newGroupSelectedRuleIds.value.includes(r.rule_id)
  );
});

function toggleGroupRuleSelection(ruleId: string) {
  const idx = newGroupSelectedRuleIds.value.indexOf(ruleId);
  if (idx !== -1) {
    newGroupSelectedRuleIds.value.splice(idx, 1);
  } else {
    newGroupSelectedRuleIds.value.push(ruleId);
  }
}

function toggleSelectAllGroupRules() {
  if (isAllGroupRulesSelected.value) {
    newGroupSelectedRuleIds.value = [];
  } else {
    const allIds = selectableRulesForNewGroup.value.map((r) => r.rule_id);
    newGroupSelectedRuleIds.value = Array.from(new Set([...newGroupSelectedRuleIds.value, ...allIds]));
  }
}

async function submitCreateGroup() {
  if (!newGroupForm.value.name.trim()) {
    showToast(t("perms.createGroup.nameRequiredToast"));
    return;
  }
  const gid = (newGroupForm.value.id || "").trim() || `group_${Date.now().toString(36)}`;
  savingGroup.value = true;
  try {
    const created = await ruleStore.createRuleGroup({
      id: gid,
      name: newGroupForm.value.name.trim(),
      description: newGroupForm.value.description.trim(),
      target_category: newGroupForm.value.target_category,
      rule_ids: newGroupSelectedRuleIds.value,
    });
    showToast(t("perms.createGroup.successToast"));
    activeGroupId.value = created.id;
    tab1Mode.value = "browse";
  } catch (err: any) {
    showToast(`创建失败: ${err.message}`);
  } finally {
    savingGroup.value = false;
  }
}

// -------------------------------------------------------------
// 3. 规则列表过滤
// -------------------------------------------------------------
const filteredRules = computed(() => {
  return ruleStore.rules.filter((r) => {
    // 组筛选 (如果处于组内视图模式)
    if (ruleScopeMode.value === "group" && activeGroup.value) {
      if (!activeGroup.value.rule_ids.includes(r.rule_id)) {
        return false;
      }
    }

    // 关键词筛选 (匹配 rule_id, description, pattern)
    if (searchKeyword.value.trim()) {
      const kw = searchKeyword.value.trim().toLowerCase();
      const matchId = (r.rule_id || "").toLowerCase().includes(kw);
      const matchDesc = (r.description || "").toLowerCase().includes(kw);
      const matchPattern = (r.pattern || "").toLowerCase().includes(kw);
      if (!matchId && !matchDesc && !matchPattern) return false;
    }

    // 类别筛选
    if (filterCategory.value !== "all" && r.rule_type !== filterCategory.value) {
      return false;
    }

    // 动作筛选
    if (filterAction.value !== "all" && r.action !== filterAction.value) {
      return false;
    }

    return true;
  });
});

async function handleToggleRule(rule: SecurityRuleItem) {
  const nextEnabled = !rule.enabled;
  try {
    await ruleStore.toggleRule(rule.rule_id, nextEnabled);
    showToast(`规则 [${rule.rule_id}] 已${nextEnabled ? '启用' : '禁用'}`);
  } catch (err: any) {
    showToast(`更新规则状态失败: ${err.message}`);
  }
}

async function handleDeleteRule(rule: SecurityRuleItem) {
  if (!confirm(t("perms.rules.deleteConfirm", { id: rule.rule_id }))) return;
  try {
    await ruleStore.deleteRule(rule.rule_id);
    showToast(`规则 [${rule.rule_id}] 已删除`);
  } catch (err: any) {
    showToast(`删除规则失败: ${err.message}`);
  }
}

async function handleSyncYaml(direction: "db_to_yaml" | "yaml_to_db") {
  syncing.value = true;
  try {
    const res = await ruleStore.syncRules(direction);
    showToast(res.message);
  } catch (err: any) {
    showToast(`同步失败: ${err.message}`);
  } finally {
    syncing.value = false;
  }
}

// -------------------------------------------------------------
// 2. 自定义规则模态框 (Create / Edit)
// -------------------------------------------------------------
const ruleModalOpen = ref(false);
const isEditingRule = ref(false);
const patternRegexError = ref<string | null>(null);

const ruleForm = ref<{
  rule_id: string;
  name: string;
  category: "command" | "code";
  platform: string;
  pattern: string;
  action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  description: string;
  enabled: boolean;
}>({
  rule_id: "",
  name: "",
  category: "command",
  platform: "all",
  pattern: "",
  action: "REQUIRE_APPROVAL",
  risk_level: "HIGH",
  description: "",
  enabled: true,
});

function validatePatternRegex() {
  if (!ruleForm.value.pattern) {
    patternRegexError.value = null;
    return;
  }
  try {
    new RegExp(ruleForm.value.pattern);
    patternRegexError.value = null;
  } catch (err: any) {
    patternRegexError.value = "正则表达式语法无效";
  }
}

function openAddRuleModal() {
  isEditingRule.value = false;
  patternRegexError.value = null;
  ruleForm.value = {
    rule_id: `CMD-CUST-${String(Math.floor(100 + Math.random() * 900))}`,
    name: "",
    category: "command",
    platform: "all",
    pattern: "",
    action: "REQUIRE_APPROVAL",
    risk_level: "HIGH",
    description: "",
    enabled: true,
  };
  ruleModalOpen.value = true;
}

function openEditRuleModal(rule: SecurityRuleItem) {
  isEditingRule.value = true;
  patternRegexError.value = null;
  ruleForm.value = {
    rule_id: rule.rule_id,
    name: rule.description || rule.rule_id,
    category: rule.rule_type,
    platform: rule.device_type || "all",
    pattern: rule.pattern,
    action: rule.action,
    risk_level: rule.risk_level,
    description: rule.description,
    enabled: rule.enabled,
  };
  ruleModalOpen.value = true;
}

async function submitRuleForm() {
  validatePatternRegex();
  if (patternRegexError.value) return;

  savingRule.value = true;
  try {
    if (isEditingRule.value) {
      await ruleStore.updateRule(ruleForm.value.rule_id, {
        name: ruleForm.value.name,
        category: ruleForm.value.category,
        platform: ruleForm.value.platform,
        pattern: ruleForm.value.pattern,
        action: ruleForm.value.action,
        risk_level: ruleForm.value.risk_level,
        description: ruleForm.value.description,
        enabled: ruleForm.value.enabled,
      });
      showToast(`规则 [${ruleForm.value.rule_id}] 已保存更新`);
    } else {
      await ruleStore.createRule({
        rule_id: ruleForm.value.rule_id,
        name: ruleForm.value.name,
        category: ruleForm.value.category,
        platform: ruleForm.value.platform,
        pattern: ruleForm.value.pattern,
        action: ruleForm.value.action,
        risk_level: ruleForm.value.risk_level,
        description: ruleForm.value.description,
        enabled: ruleForm.value.enabled,
      });
      showToast(`规则 [${ruleForm.value.rule_id}] 已成功创建生效`);
    }
    ruleModalOpen.value = false;
  } catch (err: any) {
    showToast(`保存规则失败: ${err.message}`);
  } finally {
    savingRule.value = false;
  }
}

// -------------------------------------------------------------
// 3. 设备规则治理与私有规则覆盖
// -------------------------------------------------------------
function getGroupName(groupId: string): string {
  const g = ruleStore.ruleGroups.find((item) => item.id === groupId);
  return g ? g.name : groupId;
}

async function handleAddDeviceGroup(dev: DeviceItem, groupId: string) {
  if (!groupId) return;
  const currentGroups = Array.from(new Set([...(dev.rule_groups || []), groupId]));
  try {
    await deviceStore.updateDeviceRuleGroups(dev.id, currentGroups);
    showToast(`设备 ${dev.name} 已绑定规则组`);
  } catch (err: any) {
    showToast(`绑定规则组失败: ${err.message}`);
  }
}

async function handleRemoveDeviceGroup(dev: DeviceItem, groupId: string) {
  const currentGroups = (dev.rule_groups || []).filter((g) => g !== groupId);
  try {
    await deviceStore.updateDeviceRuleGroups(dev.id, currentGroups);
    showToast(`设备 ${dev.name} 已解除规则组`);
  } catch (err: any) {
    showToast(`解绑规则组失败: ${err.message}`);
  }
}

// 单机私有规则覆盖 Drawer/Modal
const deviceExtraModalOpen = ref(false);
const currentExtraDevice = ref<DeviceItem | null>(null);
const deviceExtraRulesList = ref<DeviceExtraRuleItem[]>([]);
const newExtraRule = ref<{
  name: string;
  pattern: string;
  action: "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK";
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  reason: string;
}>({
  name: "",
  pattern: "",
  action: "BLOCK",
  risk_level: "HIGH",
  reason: "",
});

function openDeviceExtraRulesModal(dev: DeviceItem) {
  currentExtraDevice.value = dev;
  deviceExtraRulesList.value = JSON.parse(JSON.stringify(dev.extra_rules || []));
  newExtraRule.value = {
    name: "",
    pattern: "",
    action: "BLOCK",
    risk_level: "HIGH",
    reason: "",
  };
  deviceExtraModalOpen.value = true;
}

function addExtraRuleToList() {
  if (!newExtraRule.value.name.trim() || !newExtraRule.value.pattern.trim()) {
    showToast("请填写完整的私有规则名称和匹配正则");
    return;
  }
  deviceExtraRulesList.value.push({
    id: `DEV-EXT-${Date.now().toString(36).toUpperCase()}`,
    name: newExtraRule.value.name.trim(),
    pattern: newExtraRule.value.pattern.trim(),
    action: newExtraRule.value.action,
    risk_level: newExtraRule.value.risk_level,
    reason: newExtraRule.value.reason.trim(),
    enabled: true,
  });
  newExtraRule.value = {
    name: "",
    pattern: "",
    action: "BLOCK",
    risk_level: "HIGH",
    reason: "",
  };
}

function removeExtraRule(idx: number) {
  deviceExtraRulesList.value.splice(idx, 1);
}

async function saveDeviceExtraRules() {
  if (!currentExtraDevice.value) return;
  savingDeviceExtra.value = true;
  try {
    await deviceStore.updateDeviceExtraRules(currentExtraDevice.value.id, deviceExtraRulesList.value);
    showToast(t("perms.devGov.savedSuccess"));
    deviceExtraModalOpen.value = false;
  } catch (err: any) {
    showToast(`保存私有规则失败: ${err.message}`);
  } finally {
    savingDeviceExtra.value = false;
  }
}

// -------------------------------------------------------------
// 初始化
// -------------------------------------------------------------
onMounted(async () => {
  if (deviceStore.devices.length === 0) {
    await deviceStore.fetchDevices();
  }
  await Promise.all([
    ruleStore.fetchRules(),
    ruleStore.fetchRuleGroups(),
  ]);
});
</script>
