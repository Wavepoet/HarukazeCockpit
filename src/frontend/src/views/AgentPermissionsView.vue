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
              ? 'bg-[var(--theme-primary)] text-white shadow-sm'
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
              ? 'bg-[var(--theme-primary)] text-white shadow-sm'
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
      <!-- 1.1 规则组概览卡片 (Rule Groups Grid) -->
      <div class="space-y-3">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-sm font-bold text-[var(--theme-text-title)] flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)]"></span>
              {{ t('perms.groups.title') }}
            </h2>
            <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
              {{ t('perms.groups.subtitle') }}
            </p>
          </div>
          <span v-if="selectedGroupFilter" class="flex items-center gap-2">
            <span class="text-xs text-[var(--theme-text-muted)]">已按组筛选</span>
            <button
              @click="selectedGroupFilter = null"
              class="px-2 py-0.5 rounded text-xs bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] hover:bg-[var(--theme-border)]"
            >
              清除组筛选
            </button>
          </span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div
            v-for="grp in ruleStore.ruleGroups"
            :key="grp.id"
            @click="toggleGroupFilter(grp.id)"
            :class="[
              'p-4 rounded-2xl border transition-all cursor-pointer relative overflow-hidden flex flex-col justify-between gap-3',
              selectedGroupFilter === grp.id
                ? 'bg-[var(--theme-primary-bg)] border-[var(--theme-primary)] shadow-md'
                : 'bg-[var(--theme-bg-card)] border-[var(--theme-border)] hover:border-[var(--theme-primary-border)] hover:shadow-sm'
            ]"
          >
            <div class="space-y-2">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-bold text-[var(--theme-text-title)] truncate">{{ grp.name }}</span>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)] flex-shrink-0">
                  {{ grp.is_builtin ? t('perms.groups.builtin') : t('perms.groups.custom') }}
                </span>
              </div>
              <p class="text-[11px] text-[var(--theme-text-muted)] line-clamp-2 leading-relaxed">
                {{ grp.description }}
              </p>
            </div>

            <div class="space-y-2 pt-2 border-t border-[var(--theme-border-subtle)]">
              <div class="flex items-center justify-between text-[11px]">
                <span class="text-[var(--theme-text-muted)]">{{ t('perms.groups.rulesList') }}</span>
                <span class="font-mono font-bold text-[var(--theme-primary)]">
                  {{ t('perms.groups.ruleCount', { count: grp.rule_ids.length }) }}
                </span>
              </div>
              <div class="flex flex-wrap gap-1 max-h-16 overflow-y-auto">
                <span
                  v-for="rid in grp.rule_ids"
                  :key="rid"
                  class="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] border border-[var(--theme-border)]"
                >
                  {{ rid }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 1.2 安全规则总库与过滤器 (Security Rule Registry Table) -->
      <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
        <!-- 表格工具栏 -->
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-[var(--theme-border)]">
          <div>
            <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('perms.rules.title') }}</h2>
            <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
              共加载 {{ filteredRules.length }} 条安全拦截规则 (支持热重载)
            </p>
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
                  暂无匹配规则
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
                      编辑
                    </button>
                    <button
                      @click="handleDeleteRule(rule)"
                      class="px-2 py-1 rounded text-[11px] text-rose-500 hover:bg-rose-500/10"
                    >
                      删除
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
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
            <span class="font-bold text-[var(--theme-primary)]">生效优先级:</span>
            <span>单机私有规则 > 设备绑定规则组 > 全局默认基线</span>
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
                    <span>配置单机覆盖</span>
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
import type { DeviceExtraRuleItem, DeviceItem, SecurityRuleItem } from "../types/models";

const deviceStore = useDeviceStore();
const ruleStore = useRuleStore();
const { t } = useI18n();

// Tab 状态
const activeTab = ref<"ruleGroups" | "deviceGovernance">("ruleGroups");

// 搜索与过滤
const selectedGroupFilter = ref<string | null>(null);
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
// 1. 规则组与规则库过滤
// -------------------------------------------------------------
function toggleGroupFilter(groupId: string) {
  if (selectedGroupFilter.value === groupId) {
    selectedGroupFilter.value = null;
  } else {
    selectedGroupFilter.value = groupId;
  }
}

const filteredRules = computed(() => {
  return ruleStore.rules.filter((r) => {
    // 组筛选
    if (selectedGroupFilter.value) {
      const targetGroup = ruleStore.ruleGroups.find((g) => g.id === selectedGroupFilter.value);
      if (targetGroup && !targetGroup.rule_ids.includes(r.rule_id)) {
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
