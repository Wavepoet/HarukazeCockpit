<template>
  <div class="h-full flex flex-col p-6 overflow-y-auto">
    <!-- 顶部标题栏 -->
    <div class="flex items-center justify-between pb-4 border-b border-[var(--theme-border)] flex-shrink-0">
      <div>
        <h1 class="text-xl font-bold text-[var(--theme-text-title)] tracking-tight">{{ t('settings.title') }}</h1>
      </div>

      <!-- 保存提示状态 -->
      <div class="flex items-center gap-2">
        <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
          <span class="w-1.5 h-1.5 rounded-full bg-[var(--theme-primary)]"></span>
          {{ t('settings.autoPersisted') }}
        </span>
      </div>
    </div>

    <!-- 主体区域：分类 Tab + 设置内容面板 -->
    <div class="mt-6 flex flex-col md:flex-row gap-6 flex-1 min-h-0">
      <!-- 左侧分类侧栏导航 -->
      <div class="w-full md:w-56 flex-shrink-0 flex flex-row md:flex-col gap-1.5 p-1.5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm h-fit">
        <button
          v-for="tab in settingTabs"
          :key="tab.id"
          @click="activeTab = tab.id"
          class="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all text-left"
          :class="activeTab === tab.id ? 'bg-[var(--theme-primary)] text-white shadow-sm' : 'text-[var(--theme-text-body)] hover:bg-[var(--theme-border-subtle)] hover:text-[var(--theme-text-title)]'"
        >
          <span class="w-4 h-4 flex items-center justify-center">
            <component :is="tab.icon" class="w-4 h-4" />
          </span>
          <span class="truncate flex-1">{{ tab.label }}</span>
        </button>
      </div>

      <!-- 右侧设置工作台卡片 -->
      <div class="flex-1 overflow-y-auto pr-1">
        <!-- 1. 系统设置 (皮肤、运行模式、语言) -->
        <div v-if="activeTab === 'system'" class="space-y-6">
          <!-- 界面皮肤外观 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.title') }}</h2>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 pt-1">
              <!-- 1. 暖色仪表盘 -->
              <div
                @click="themeStore.applyTheme('warm')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="themeStore.currentTheme === 'warm' ? 'border-[var(--theme-primary)] bg-[var(--theme-primary-bg)]/20 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-[#d4a088] border border-black/10"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.warm') }}</span>
                  </div>
                  <span v-if="themeStore.currentTheme === 'warm'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-white">{{ t('settings.theme.active') }}</span>
                </div>
                <div class="flex gap-1.5 pt-1">
                  <span class="w-4 h-4 rounded-full bg-[#d4a088]"></span>
                  <span class="w-4 h-4 rounded-full bg-[#faf8f5] border border-gray-300"></span>
                  <span class="w-4 h-4 rounded-full bg-[#4a9d9a]"></span>
                  <span class="w-4 h-4 rounded-full bg-[#c17767]"></span>
                </div>
              </div>

              <!-- 2. 暖色暗色 -->
              <div
                @click="themeStore.applyTheme('warm-dark')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="themeStore.currentTheme === 'warm-dark' ? 'border-[var(--theme-primary)] bg-[var(--theme-primary-bg)]/20 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-[#1e1917] border border-[#56aba8]/60"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.warmDark') }}</span>
                  </div>
                  <span v-if="themeStore.currentTheme === 'warm-dark'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-white">{{ t('settings.theme.active') }}</span>
                </div>
                <div class="flex gap-1.5 pt-1">
                  <span class="w-4 h-4 rounded-full bg-[#1e1917] border border-white/20"></span>
                  <span class="w-4 h-4 rounded-full bg-[#2a221f] border border-white/10"></span>
                  <span class="w-4 h-4 rounded-full bg-[#56aba8]"></span>
                  <span class="w-4 h-4 rounded-full bg-[#d98573]"></span>
                </div>
              </div>

              <!-- 3. Notion 极简风 -->
              <div
                @click="themeStore.applyTheme('notion')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="themeStore.currentTheme === 'notion' ? 'border-[#eb5757] bg-[#fdebec]/30 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-[#eb5757]"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.notion') }}</span>
                  </div>
                  <span v-if="themeStore.currentTheme === 'notion'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[#eb5757] text-white">{{ t('settings.theme.active') }}</span>
                </div>
                <div class="flex gap-1.5 pt-1">
                  <span class="w-4 h-4 rounded-full bg-[#f7f6f3] border border-gray-300"></span>
                  <span class="w-4 h-4 rounded-full bg-[#ffffff] border border-gray-300"></span>
                  <span class="w-4 h-4 rounded-full bg-[#eb5757]"></span>
                  <span class="w-4 h-4 rounded-full bg-[#37352f]"></span>
                </div>
              </div>

              <!-- 4. Notion 暗色 -->
              <div
                @click="themeStore.applyTheme('notion-dark')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="themeStore.currentTheme === 'notion-dark' ? 'border-[#eb5757] bg-[#eb5757]/15 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-[#191919] border border-[#eb5757]/60"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.notionDark') }}</span>
                  </div>
                  <span v-if="themeStore.currentTheme === 'notion-dark'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[#eb5757] text-white">{{ t('settings.theme.active') }}</span>
                </div>
                <div class="flex gap-1.5 pt-1">
                  <span class="w-4 h-4 rounded-full bg-[#191919] border border-white/20"></span>
                  <span class="w-4 h-4 rounded-full bg-[#202020] border border-white/10"></span>
                  <span class="w-4 h-4 rounded-full bg-[#eb5757]"></span>
                  <span class="w-4 h-4 rounded-full bg-[#ececec]"></span>
                </div>
              </div>
            </div>
          </div>

          <!-- 运行服务与网关状态 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3 flex items-center justify-between">
              <div>
                <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.gateway.title') }}</h2>
                <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                  {{ t('settings.gateway.desc') }}
                </p>
              </div>
              <button
                @click="handleProbe"
                class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-[var(--theme-border-subtle)] hover:bg-[var(--theme-border)] text-[var(--theme-text-title)] border border-[var(--theme-border)] transition-colors flex items-center gap-1.5"
              >
                <span>{{ t('settings.gateway.probe') }}</span>
              </button>
            </div>

            <div class="p-4 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-center justify-between">
              <div class="flex items-center gap-3">
                <span class="w-3 h-3 rounded-full" :class="modeStore.backendOnline ? 'bg-[var(--theme-primary)] animate-pulse' : 'bg-[var(--theme-danger)]'"></span>
                <div class="flex flex-col">
                  <div class="flex items-center gap-2">
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">
                      {{ modeStore.backendOnline ? t('settings.gateway.online') : t('settings.gateway.offline') }}
                    </span>
                    <span
                      class="px-2 py-0.5 rounded text-[10px] font-bold"
                      :class="modeStore.backendOnline ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)]' : 'bg-[var(--theme-danger-bg)] text-[var(--theme-danger)]'"
                    >
                      {{ modeStore.backendOnline ? t('settings.gateway.healthy') : t('settings.gateway.unhealthy') }}
                    </span>
                  </div>
                  <span class="text-[11px] text-[var(--theme-text-muted)] mt-0.5">
                    {{ t('settings.gateway.details') }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 语言偏好设置 (Dropdown Select) -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.lang.title') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                {{ t('settings.lang.desc') }}
              </p>
            </div>
            <div class="space-y-2">
              <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.lang.selectLabel') }}</label>
              <select
                v-model="settingsStore.language"
                @change="handleLanguageChange"
                class="w-full px-3.5 py-2.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none"
              >
                <option value="zh-CN">{{ t('settings.lang.zh') }}</option>
                <option value="en-US">{{ t('settings.lang.en') }}</option>
              </select>
            </div>
          </div>
        </div>

        <!-- 2. AI 设置 (API、Skills、MCP) -->
        <div v-else-if="activeTab === 'ai'" class="space-y-6">
          <!-- LLM 接口设置 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.ai.title') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                {{ t('settings.ai.desc') }}
              </p>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.ai.endpoint') }}</label>
                <input
                  v-model="settingsStore.llmEndpoint"
                  type="text"
                  placeholder="https://api.deepseek.com/v1"
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-mono"
                />
              </div>

              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.ai.model') }}</label>
                <input
                  v-model="settingsStore.llmModel"
                  type="text"
                  placeholder="deepseek-reasoner"
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-mono"
                />
              </div>

              <div class="space-y-1.5 md:col-span-2">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.ai.apiKey') }}</label>
                <input
                  v-model="settingsStore.llmApiKey"
                  type="password"
                  placeholder="sk-..."
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-mono"
                />
              </div>
            </div>
          </div>

          <!-- Skills 技能管理 (紧凑双列网格 + 搜索 + 统计) -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[var(--theme-border)] pb-3">
              <div>
                <div class="flex items-center gap-2.5">
                  <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.ai.skillsTitle') }}</h2>
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)]" v-html="t('settings.ai.skillsEnabledCount', { enabled: enabledSkillsCount, total: totalSkillsCount })"></span>
                </div>
                <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                  {{ t('settings.ai.skillsDesc') }}
                </p>
              </div>

              <!-- 搜索与快捷操作 -->
              <div class="flex items-center gap-2">
                <div class="relative w-44">
                  <input
                    v-model="skillSearchQuery"
                    type="text"
                    :placeholder="t('settings.ai.skillsSearch')"
                    class="w-full pl-7 pr-2.5 py-1.5 rounded-lg text-xs bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-[var(--theme-text-title)] placeholder:text-[var(--theme-text-muted)] focus:outline-none focus:border-[var(--theme-primary)]"
                  />
                  <svg class="w-3.5 h-3.5 text-[var(--theme-text-muted)] absolute left-2 top-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <circle cx="11" cy="11" r="8"></circle>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                  </svg>
                </div>
                <button
                  @click="settingsStore.setAllSkills(true)"
                  class="px-2 py-1 rounded text-[11px] font-medium border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary)] text-[var(--theme-text-title)] transition-colors whitespace-nowrap cursor-pointer"
                  :title="t('settings.ai.skillsEnableAllTooltip')"
                >
                  {{ t('settings.ai.skillsEnableAll') }}
                </button>
                <button
                  @click="settingsStore.setAllSkills(false)"
                  class="px-2 py-1 rounded text-[11px] font-medium border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-border-active)] text-[var(--theme-text-muted)] transition-colors whitespace-nowrap cursor-pointer"
                  :title="t('settings.ai.skillsDisableAllTooltip')"
                >
                  {{ t('settings.ai.skillsDisableAll') }}
                </button>
              </div>
            </div>

            <!-- 紧凑双列网格与限高滚动容器 -->
            <div class="max-h-80 overflow-y-auto pr-1">
              <div v-if="filteredSkills.length > 0" class="grid grid-cols-1 lg:grid-cols-2 gap-2.5">
                <div
                  v-for="skill in filteredSkills"
                  :key="skill.id"
                  class="flex items-center justify-between p-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-border-active)] transition-all group"
                >
                  <div class="min-w-0 pr-2">
                    <div class="flex items-center gap-1.5">
                      <span
                        class="w-2 h-2 rounded-full flex-shrink-0"
                        :class="skill.enabled ? 'bg-[var(--theme-primary)] shadow-sm' : 'bg-zinc-400 dark:bg-zinc-600'"
                      ></span>
                      <span class="text-xs font-bold text-[var(--theme-text-title)] truncate">{{ t('settings.skill.' + skill.id + '.name', undefined, skill.name) }}</span>
                      <span class="px-1.5 py-0.2 rounded text-[9px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] flex-shrink-0">
                        {{ skill.id }}
                      </span>
                    </div>
                    <p class="text-[11px] text-[var(--theme-text-muted)] mt-1 truncate" :title="t('settings.skill.' + skill.id + '.desc', undefined, skill.description)">
                      {{ t('settings.skill.' + skill.id + '.desc', undefined, skill.description) }}
                    </p>
                  </div>

                  <button
                    @click="settingsStore.toggleSkill(skill.id)"
                    class="px-2.5 py-1 rounded-lg text-[11px] font-bold flex-shrink-0 transition-colors cursor-pointer"
                    :class="skill.enabled ? 'bg-[var(--theme-primary)] text-white shadow-sm' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'"
                  >
                    {{ skill.enabled ? t('settings.ai.skillEnabled') : t('settings.ai.skillDisabled') }}
                  </button>
                </div>
              </div>
              <div v-else class="text-center py-6 text-xs text-[var(--theme-text-muted)] border border-dashed border-[var(--theme-border)] rounded-xl">
                {{ t('settings.ai.skillsEmpty', { query: skillSearchQuery }) }}
              </div>
            </div>
          </div>

          <!-- MCP 外部服务器配置 (紧凑列表与添加弹窗) -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
              <div>
                <div class="flex items-center gap-2.5">
                  <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.ai.mcpTitle') }}</h2>
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)]">
                    {{ t('settings.ai.mcpCount', { count: settingsStore.mcpServers.length }) }}
                  </span>
                </div>
                <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                  {{ t('settings.ai.mcpDesc') }}
                </p>
              </div>

              <button
                @click="openAddMcpModal"
                class="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 shadow-sm transition-all cursor-pointer"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
                </svg>
                {{ t('settings.ai.mcpAddBtn') }}
              </button>
            </div>

            <div class="max-h-60 overflow-y-auto pr-1">
              <div v-if="settingsStore.mcpServers.length > 0" class="grid grid-cols-1 lg:grid-cols-2 gap-2.5">
                <div
                  v-for="mcp in settingsStore.mcpServers"
                  :key="mcp.id"
                  class="flex items-center justify-between p-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] text-xs"
                >
                  <div class="flex flex-col min-w-0 pr-2">
                    <span class="font-bold text-[var(--theme-text-title)] truncate">{{ mcp.name }}</span>
                    <span class="font-mono text-[var(--theme-text-muted)] text-[10px] truncate" :title="mcp.endpoint">{{ mcp.endpoint }}</span>
                  </div>
                  <div class="flex items-center gap-2.5 flex-shrink-0">
                    <span class="inline-flex items-center gap-1 text-[10px] text-[var(--theme-primary)] font-bold">
                      <span class="w-1.5 h-1.5 rounded-full bg-[var(--theme-primary)]"></span>
                      {{ t('settings.ai.mcpReady') }}
                    </span>
                    <button
                      @click="settingsStore.removeMcpServer(mcp.id)"
                      class="text-[var(--theme-danger)] hover:underline text-xs p-1 cursor-pointer"
                      :title="t('settings.ai.mcpRemoveTooltip')"
                    >
                      {{ t('settings.ai.mcpRemove') }}
                    </button>
                  </div>
                </div>
              </div>
              <div v-else class="text-center py-6 text-xs text-[var(--theme-text-muted)] border border-dashed border-[var(--theme-border)] rounded-xl">
                {{ t('settings.ai.mcpEmpty') }}
              </div>
            </div>
          </div>
        </div>

        <!-- 3. Agent 策略设置 -->
        <div v-else-if="activeTab === 'strategy'" class="space-y-6">
          <!-- 架构与编排模式 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.arch.title') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                {{ t('settings.arch.desc') }}
              </p>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <!-- 1. 单 Agent 全栈运维 -->
              <div
                @click="settingsStore.agentMode = 'single'; showToast(t('settings.arch.switchedSingle'), 'success')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="settingsStore.agentMode === 'single' ? 'border-[var(--theme-primary)] bg-[var(--theme-primary-bg)]/20 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-[var(--theme-primary)]"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.arch.single') }}</span>
                  </div>
                  <span v-if="settingsStore.agentMode === 'single'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-white">{{ t('settings.arch.current') }}</span>
                </div>
                <p class="text-xs text-[var(--theme-text-muted)] leading-relaxed">
                  {{ t('settings.arch.singleDesc') }}
                </p>
              </div>

              <!-- 2. 双 Agent 专业协同 -->
              <div
                @click="settingsStore.agentMode = 'dual'; showToast(t('settings.arch.switchedDual'), 'success')"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="settingsStore.agentMode === 'dual' ? 'border-[var(--theme-primary)] bg-[var(--theme-primary-bg)]/20 shadow-md' : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full bg-blue-500"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t('settings.arch.dual') }}</span>
                  </div>
                  <span v-if="settingsStore.agentMode === 'dual'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-white">{{ t('settings.arch.current') }}</span>
                </div>
                <p class="text-xs text-[var(--theme-text-muted)] leading-relaxed">
                  {{ t('settings.arch.dualDesc') }}
                </p>
              </div>
            </div>
          </div>

          <!-- 协同与风控策略 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-5">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.strategy.title') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                {{ t('settings.strategy.desc') }}
              </p>
            </div>

            <div class="space-y-4">
              <div v-if="settingsStore.agentMode === 'dual'" class="space-y-2">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.strategy.collabLabel') }}</label>
                <select
                  v-model="settingsStore.collaborationMode"
                  class="w-full px-3.5 py-2.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none"
                >
                  <option value="autonomous">{{ t('settings.strategy.collabAuto') }}</option>
                  <option value="interactive">{{ t('settings.strategy.collabInter') }}</option>
                </select>
              </div>

              <div class="space-y-2">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.strategy.reflectionLabel') }}</label>
                <select
                  v-model="settingsStore.reflectionDepth"
                  class="w-full px-3.5 py-2.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none"
                >
                  <option value="deep">{{ t('settings.strategy.reflectionDeep') }}</option>
                  <option value="standard">{{ t('settings.strategy.reflectionStd') }}</option>
                  <option value="fast">{{ t('settings.strategy.reflectionFast') }}</option>
                </select>
              </div>

              <div class="space-y-2">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.strategy.gateLabel') }}</label>
                <select
                  v-model="settingsStore.approvalThreshold"
                  class="w-full px-3.5 py-2.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none"
                >
                  <option value="P0_P1">{{ t('settings.strategy.gateP0P1') }}</option>
                  <option value="ALL">{{ t('settings.strategy.gateAll') }}</option>
                  <option value="NONE">{{ t('settings.strategy.gateNone') }}</option>
                </select>
              </div>
            </div>
          </div>
        </div>

        <!-- 4. 其他设置 -->
        <div v-else class="space-y-6">
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.other.title') }}</h2>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.other.probeInterval') }}</label>
                <input
                  v-model.number="settingsStore.probeIntervalSeconds"
                  type="number"
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-mono"
                />
              </div>

              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.other.retentionDays') }}</label>
                <input
                  v-model.number="settingsStore.logRetentionDays"
                  type="number"
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none font-mono"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 模式切换浮动反馈 Toast -->
    <Transition name="fade">
      <div
        v-if="toastMessage"
        class="fixed bottom-8 right-8 z-50 flex items-center gap-2.5 px-5 py-3 rounded-2xl text-xs font-semibold shadow-2xl border backdrop-blur-md transition-all"
        :class="toastType === 'success' ? 'bg-[var(--theme-primary-bg)] border-[var(--theme-primary-border)] text-[var(--theme-primary)]' : 'bg-[var(--theme-accent-bg)] border-[var(--theme-accent-border)] text-[var(--theme-accent)]'"
      >
        <span class="w-2 h-2 rounded-full animate-ping" :class="toastType === 'success' ? 'bg-[var(--theme-primary)]' : 'bg-[var(--theme-accent)]'"></span>
        <span>{{ toastMessage }}</span>
      </div>
    </Transition>
    <!-- 添加 MCP 端点弹窗 -->
    <div
      v-if="showAddMcpModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
    >
      <div class="w-full max-w-md bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
          <h3 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.ai.mcpModalTitle') }}</h3>
          <button @click="showAddMcpModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg leading-none cursor-pointer">
            &times;
          </button>
        </div>

        <div class="space-y-3">
          <div>
            <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.ai.mcpModalName') }}</label>
            <input
              v-model="newMcpName"
              type="text"
              :placeholder="t('settings.ai.mcpModalNamePlaceholder')"
              class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.ai.mcpModalEndpoint') }}</label>
            <input
              v-model="newMcpEndpoint"
              type="text"
              :placeholder="t('settings.ai.mcpModalEndpointPlaceholder')"
              class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] font-mono focus:outline-none focus:border-[var(--theme-primary)]"
            />
          </div>
        </div>

        <div class="flex items-center justify-end gap-2.5 pt-2 border-t border-[var(--theme-border)]">
          <button
            @click="showAddMcpModal = false"
            class="px-4 py-2 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] transition-colors cursor-pointer"
          >
            {{ t('settings.ai.mcpModalCancel') }}
          </button>
          <button
            @click="confirmAddMcp"
            :disabled="!newMcpName.trim() || !newMcpEndpoint.trim()"
            class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 disabled:opacity-50 transition-all shadow-sm cursor-pointer"
          >
            {{ t('settings.ai.mcpModalConfirm') }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, h } from "vue";
import { useThemeStore } from "../stores/themeStore";
import { useModeStore } from "../stores/modeStore";
import { useSettingsStore } from "../stores/settingsStore";
import { useI18n } from "../i18n";

const themeStore = useThemeStore();
const modeStore = useModeStore();
const settingsStore = useSettingsStore();
const { t } = useI18n();

const activeTab = ref("system");
const toastMessage = ref("");
const toastType = ref<"success" | "info">("success");
let toastTimer: number | null = null;

// Skills 搜索与统计
const skillSearchQuery = ref("");
const filteredSkills = computed(() => {
  const q = skillSearchQuery.value.trim().toLowerCase();
  if (!q) return settingsStore.skills;
  return settingsStore.skills.filter(
    (s) =>
      s.name.toLowerCase().includes(q) ||
      s.id.toLowerCase().includes(q) ||
      s.description.toLowerCase().includes(q)
  );
});
const enabledSkillsCount = computed(() => settingsStore.skills.filter((s) => s.enabled).length);
const totalSkillsCount = computed(() => settingsStore.skills.length);

// MCP 管理状态
const showAddMcpModal = ref(false);
const newMcpName = ref("");
const newMcpEndpoint = ref("");

function openAddMcpModal() {
  newMcpName.value = "";
  newMcpEndpoint.value = "";
  showAddMcpModal.value = true;
}

function confirmAddMcp() {
  if (!newMcpName.value.trim() || !newMcpEndpoint.value.trim()) return;
  settingsStore.addMcpServer(newMcpName.value.trim(), newMcpEndpoint.value.trim());
  showToast(t("settings.ai.mcpAdded", { name: newMcpName.value.trim() }), "success");
  showAddMcpModal.value = false;
}

function showToast(msg: string, type: "success" | "info" = "success") {
  toastMessage.value = msg;
  toastType.value = type;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toastMessage.value = "";
  }, 3500);
}

function handleLanguageChange() {
  showToast(t("settings.lang.switched"), "success");
}

async function handleProbe() {
  await modeStore.probeBackend();
  if (modeStore.backendOnline) {
    showToast(t("settings.gateway.probeHealthy"), "success");
  } else {
    showToast(t("settings.gateway.probeOffline"), "info");
  }
}

const settingTabs = computed(() => [
  {
    id: "system",
    label: t("settings.tab.system"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("circle", { cx: "12", cy: "12", r: "3" }),
        h("path", { d: "M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" }),
      ]),
  },
  {
    id: "ai",
    label: t("settings.tab.ai"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M12 2a2 2 0 0 1 2 2v2h4a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4V4a2 2 0 0 1 2-2z" }),
        h("circle", { cx: "9", cy: "11", r: "1" }),
        h("circle", { cx: "15", cy: "11", r: "1" }),
        h("path", { d: "M9 15h6" }),
      ]),
  },
  {
    id: "strategy",
    label: t("settings.tab.strategy"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" }),
      ]),
  },
  {
    id: "other",
    label: t("settings.tab.other"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("circle", { cx: "12", cy: "12", r: "10" }),
        h("line", { x1: "12", y1: "16", x2: "12", y2: "12" }),
        h("line", { x1: "12", y1: "8", x2: "12.01", y2: "8" }),
      ]),
  },
]);
</script>
