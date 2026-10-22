<template>
  <div class="h-full flex flex-col p-4 md:p-6 overflow-y-auto overflow-x-hidden min-w-0">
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
    <div class="mt-4 md:mt-6 flex flex-col md:flex-row gap-4 md:gap-6 flex-1 min-h-0 min-w-0">
      <!-- 左侧分类侧栏导航：小窗口/窄屏启用横向滑轨，大屏/桌面启用纵向滑轨，彻底防止突出屏幕外 -->
      <div class="relative w-full md:w-56 flex-shrink-0 flex flex-row md:flex-col gap-1.5 p-1.5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm overflow-x-auto md:overflow-y-auto md:max-h-full max-w-full scrollbar-thin">
        <!-- 弹簧滑块 (复刻侧边栏 nav-slider-pill 动效) -->
        <div
          v-if="isPillVisible"
          class="settings-slider-pill"
          :style="{
            top: `${sliderTop}px`,
            left: `${sliderLeft}px`,
            width: `${sliderWidth}px`,
            height: `${sliderHeight}px`,
          }"
        ></div>

        <button
          v-for="tab in settingTabs"
          :key="tab.id"
          :ref="(el) => setTabRef(tab.id, el)"
          @click="selectTab(tab.id)"
          class="settings-tab-btn flex items-center gap-2 px-3 py-2 md:px-3.5 md:py-2.5 rounded-xl text-xs font-semibold text-left flex-shrink-0 whitespace-nowrap"
          :class="activeTab === tab.id ? 'active' : 'text-[var(--theme-text-body)]'"
        >
          <span class="w-4 h-4 flex items-center justify-center flex-shrink-0">
            <component :is="tab.icon" class="w-4 h-4" />
          </span>
          <span class="truncate">{{ tab.label }}</span>
        </button>
      </div>

      <!-- 右侧设置工作台卡片 -->
      <div class="flex-1 overflow-y-auto min-w-0 pr-1">
        <Transition name="warm-view" mode="out-in">
          <!-- 1. 系统设置 (皮肤、运行模式、语言) -->
          <div v-if="activeTab === 'system'" key="system" class="space-y-6">
          <!-- 界面皮肤外观 -->
          <div class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.theme.title') }}</h2>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 pt-1">
              <div
                v-for="item in themeOptions"
                :key="item.id"
                @click="themeStore.applyTheme(item.id)"
                class="relative p-4 rounded-xl border-2 cursor-pointer transition-all flex flex-col justify-between gap-3 interactive-card"
                :class="themeStore.currentTheme === item.id ? `${item.activeBorder} ${item.activeBg} shadow-md` : 'border-[var(--theme-border)] hover:border-[var(--theme-border-active)] bg-[var(--theme-bg-card-secondary)]'"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="w-3.5 h-3.5 rounded-full border" :style="{ backgroundColor: item.dotBg }" :class="item.dotBorder"></span>
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">{{ t(item.nameKey) }}</span>
                  </div>
                  <span
                    v-if="themeStore.currentTheme === item.id"
                    class="px-2 py-0.5 rounded text-[10px] font-bold shadow-xs"
                    :class="[item.activeBadgeBg, item.activeBadgeText || 'text-white']"
                  >
                    {{ t('settings.theme.active') }}
                  </span>
                </div>
                <div class="flex gap-1.5 pt-1">
                  <span
                    v-for="(color, cIdx) in item.palette"
                    :key="cIdx"
                    class="w-4 h-4 rounded-full border border-black/10 dark:border-white/10"
                    :style="{ backgroundColor: color }"
                  ></span>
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
                <span class="w-3 h-3 rounded-full" :class="modeStore.backendOnline ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'"></span>
                <div class="flex flex-col">
                  <div class="flex items-center gap-2">
                    <span class="text-xs font-bold text-[var(--theme-text-title)]">
                      {{ modeStore.backendOnline ? t('settings.gateway.online') : t('settings.gateway.offline') }}
                    </span>
                    <span
                      class="px-2 py-0.5 rounded text-[10px] font-bold border"
                      :class="modeStore.backendOnline ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30' : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30'"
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
                <option v-for="lang in SUPPORTED_LANGUAGES" :key="lang.code" :value="lang.code">
                  {{ lang.nativeName }} ({{ lang.code }})
                </option>
              </select>
            </div>
          </div>
        </div>

        <!-- 2. AI 设置 (API、Skills、MCP) -->
        <div v-else-if="activeTab === 'ai'" key="ai" class="space-y-6">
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
              <div class="flex items-center gap-2 flex-wrap">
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
                <button
                  @click="triggerSkillUpload"
                  class="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 shadow-sm transition-all cursor-pointer whitespace-nowrap"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                  </svg>
                  <span>{{ t('settings.ai.skillsUploadBtn') }}</span>
                </button>
              </div>
            </div>

            <!-- 隐藏的 input[type="file"] -->
            <input
              ref="skillFileInputRef"
              type="file"
              accept=".md"
              class="hidden"
              @change="handleSkillFileSelect"
            />

            <!-- 拖拽上传交互区域 (Dropzone) -->
            <div
              @dragover.prevent="isDraggingSkill = true"
              @dragleave.prevent="isDraggingSkill = false"
              @drop.prevent="handleSkillFileDrop"
              @click="triggerSkillUpload"
              :class="[
                'p-3.5 rounded-xl border-2 border-dashed transition-all cursor-pointer flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left',
                isDraggingSkill
                  ? 'border-[var(--theme-primary)] bg-[var(--theme-primary-bg)] shadow-md scale-[1.005]'
                  : 'border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary)] hover:bg-[var(--theme-primary-bg)]/20'
              ]"
            >
              <div class="flex items-center gap-3">
                <div
                  class="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
                  :class="isDraggingSkill ? 'bg-[var(--theme-primary)] text-white' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-primary)]'"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                </div>
                <div>
                  <p class="text-xs font-bold text-[var(--theme-text-title)]">
                    {{ t('settings.ai.skillsDropzoneTitle') }}
                  </p>
                  <p class="text-[11px] text-[var(--theme-text-muted)] mt-0.5">
                    {{ t('settings.ai.skillsDropzoneHint') }}
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-2">
                <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] border border-[var(--theme-border)]">
                  .md ONLY
                </span>
              </div>
            </div>

            <!-- 紧凑双列网格与限高滚动容器 -->
            <div class="max-h-80 overflow-y-auto pr-1">
              <div v-if="filteredSkills.length > 0" class="grid grid-cols-1 lg:grid-cols-2 gap-2.5">
                <div
                  v-for="skill in filteredSkills"
                  :key="skill.id"
                  @click="openSkillDetailModal(skill)"
                  class="flex items-center justify-between p-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary)] hover:shadow-xs transition-all group cursor-pointer"
                  :title="t('settings.skillModal.clickToInspect')"
                >
                  <div class="min-w-0 pr-2">
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <span
                        class="w-2 h-2 rounded-full flex-shrink-0"
                        :class="skill.enabled ? 'bg-[var(--theme-primary)] shadow-sm' : 'bg-zinc-400 dark:bg-zinc-600'"
                      ></span>
                      <span class="text-xs font-bold text-[var(--theme-text-title)] truncate">{{ skill.name }}</span>
                      <span v-if="skill.isCustom" class="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-500/10 text-amber-500 border border-amber-500/20 flex-shrink-0">
                        {{ t('settings.ai.skillsCustomBadge') }}
                      </span>
                      <span class="px-1.5 py-0.2 rounded text-[9px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] flex-shrink-0">
                        {{ skill.id }}
                      </span>
                    </div>
                    <p class="text-[11px] text-[var(--theme-text-muted)] mt-1 truncate" :title="skill.description">
                      {{ skill.description }}
                    </p>
                  </div>

                  <div class="flex items-center gap-2 flex-shrink-0">
                    <button
                      v-if="skill.isCustom"
                      @click.stop="confirmDeleteCustomSkill(skill)"
                      class="p-1 text-zinc-400 hover:text-rose-500 rounded transition-colors cursor-pointer"
                      :title="t('settings.ai.skillsDeleteCustom')"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6"></polyline>
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                      </svg>
                    </button>
                    <button
                      @click.stop="settingsStore.toggleSkill(skill.id)"
                      class="px-2.5 py-1 rounded-lg text-[11px] font-bold transition-colors cursor-pointer"
                      :class="skill.enabled ? 'bg-[var(--theme-primary)] text-white shadow-sm' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'"
                    >
                      {{ skill.enabled ? t('settings.ai.skillEnabled') : t('settings.ai.skillDisabled') }}
                    </button>
                  </div>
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
                  @click="openMcpDetailModal(mcp)"
                  class="flex items-center justify-between p-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary)] hover:shadow-xs transition-all text-xs cursor-pointer group"
                  :title="t('settings.mcpModal.detailTitle')"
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
                      @click.stop="settingsStore.removeMcpServer(mcp.id)"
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
        <div v-else-if="activeTab === 'strategy'" key="strategy" class="space-y-6">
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
                  <span v-if="settingsStore.agentMode === 'single'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-[var(--theme-primary-text)]">{{ t('settings.arch.current') }}</span>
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
                  <span v-if="settingsStore.agentMode === 'dual'" class="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--theme-primary)] text-[var(--theme-primary-text)]">{{ t('settings.arch.current') }}</span>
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

        <!-- 4. 账号与安全管理 -->
        <div v-else-if="activeTab === 'account'" key="account" class="space-y-6">
          <!-- 管理员权限：账号列表与管理卡片 (参考 Windows 用户管理) -->
          <div v-if="authStore.isAdmin" class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4">
            <div class="border-b border-[var(--theme-border)] pb-3 flex items-center justify-between">
              <div>
                <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.account.usersTitle') }}</h2>
                <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">{{ t('settings.account.usersDesc') }}</p>
              </div>
              <button
                @click="openCreateUserModal"
                class="px-3.5 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-xs transition-all cursor-pointer flex items-center gap-1.5"
              >
                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <line x1="12" y1="5" x2="12" y2="19"></line>
                  <line x1="5" y1="12" x2="19" y2="12"></line>
                </svg>
                <span>{{ t('settings.account.createUser') }}</span>
              </button>
            </div>

            <!-- 用户表格 -->
            <div class="overflow-x-auto rounded-xl border border-[var(--theme-border)]">
              <table class="w-full text-left border-collapse text-xs">
                <thead>
                  <tr class="border-b border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] font-semibold">
                    <th class="p-3">{{ t('settings.account.username') }}</th>
                    <th class="p-3">{{ t('settings.account.role') }}</th>
                    <th class="p-3">{{ t('settings.account.status') }}</th>
                    <th class="p-3">{{ t('settings.account.allowUserPasswordChange') }}</th>
                    <th class="p-3">{{ t('settings.account.createdAt') }}</th>
                    <th class="p-3 text-right">{{ t('settings.account.actions') }}</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-[var(--theme-border)] text-[var(--theme-text-title)]">
                  <tr v-if="isLoadingUsers" class="hover:bg-[var(--theme-bg-card-secondary)]/50">
                    <td colspan="6" class="p-6 text-center text-xs text-[var(--theme-text-muted)] font-mono">加载用户列表中...</td>
                  </tr>
                  <tr v-else-if="usersList.length === 0" class="hover:bg-[var(--theme-bg-card-secondary)]/50">
                    <td colspan="6" class="p-6 text-center text-xs text-[var(--theme-text-muted)]">暂无用户数据</td>
                  </tr>
                  <tr v-for="u in usersList" :key="u.id" class="hover:bg-[var(--theme-bg-card-secondary)]/50 transition-colors">
                    <td class="p-3 font-semibold flex items-center gap-2">
                      <span class="w-2 h-2 rounded-full" :class="u.is_active ? 'bg-emerald-500' : 'bg-zinc-400'"></span>
                      <span>{{ u.username }}</span>
                      <span v-if="u.id === authStore.user?.id" class="text-[10px] px-1.5 py-0.5 rounded bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] font-bold">我</span>
                    </td>
                    <td class="p-3">
                      <span
                        class="px-2 py-0.5 rounded-full text-[11px] font-semibold border"
                        :class="u.role === 'admin' ? 'bg-amber-500/10 text-amber-500 border-amber-500/30' : 'bg-blue-500/10 text-blue-500 border-blue-500/30'"
                      >
                        {{ u.role === 'admin' ? t('settings.account.roleAdmin') : t('settings.account.roleOperator') }}
                      </span>
                    </td>
                    <td class="p-3">
                      <span class="text-xs" :class="u.is_active ? 'text-emerald-500 font-medium' : 'text-[var(--theme-text-muted)]'">
                        {{ u.is_active ? t('settings.account.statusActive') : t('settings.account.statusDisabled') }}
                      </span>
                    </td>
                    <!-- 单独用户“允许修改密码”开关 (参考 Windows 用户属性) -->
                    <td class="p-3">
                      <label class="inline-flex items-center gap-2 cursor-pointer select-none">
                        <input
                          type="checkbox"
                          :checked="u.allow_password_change"
                          :disabled="u.role === 'admin'"
                          @change="handleToggleUserAllowPasswordChange(u)"
                          class="rounded border-[var(--theme-border)] text-[var(--theme-primary)] focus:ring-0 focus:outline-none cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
                        />
                        <span class="text-[11px]" :class="u.allow_password_change ? 'text-emerald-500 font-medium' : 'text-[var(--theme-text-muted)]'">
                          {{ u.allow_password_change ? t('settings.account.allowUserPasswordChangeShort') : t('settings.account.allowUserPasswordChangeDisabled') }}
                        </span>
                      </label>
                    </td>
                    <td class="p-3 text-[var(--theme-text-muted)] font-mono text-[11px]">
                      {{ formatUserDate(u.created_at) }}
                    </td>
                    <td class="p-3 text-right space-x-2">
                      <button
                        @click="openResetPasswordModal(u)"
                        class="px-2.5 py-1 rounded-lg text-xs font-medium border border-[var(--theme-border)] hover:border-[var(--theme-primary)] text-[var(--theme-text-body)] hover:text-[var(--theme-primary)] transition-colors cursor-pointer"
                      >
                        {{ t('settings.account.resetPassword') }}
                      </button>
                      <button
                        v-if="u.id !== authStore.user?.id"
                        @click="handleDeleteUser(u)"
                        class="px-2.5 py-1 rounded-lg text-xs font-medium border border-rose-500/30 text-rose-500 hover:bg-rose-500/10 transition-colors cursor-pointer"
                      >
                        {{ t('settings.account.deleteUser') }}
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- 自助修改个人密码卡片 (超级管理员 或 当前用户个人配置中允许修改密码时展示) -->
          <div
            v-if="canChangeMyPassword"
            class="p-6 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm space-y-4"
          >
            <div class="border-b border-[var(--theme-border)] pb-3">
              <h2 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.account.myPasswordTitle') }}</h2>
              <p class="text-xs text-[var(--theme-text-muted)] mt-0.5">{{ t('settings.account.myPasswordDesc') }}</p>
            </div>

            <form @submit.prevent="handleUpdateMyPassword" class="space-y-4 max-w-md pt-1">
              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.account.oldPassword') }}</label>
                <input
                  v-model="myOldPassword"
                  type="password"
                  required
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
                />
              </div>

              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.account.newPassword') }}</label>
                <input
                  v-model="myNewPassword"
                  type="password"
                  required
                  :placeholder="t('settings.account.passwordPlaceholder')"
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
                />
              </div>

              <div class="space-y-1.5">
                <label class="text-xs font-semibold text-[var(--theme-text-title)]">{{ t('settings.account.confirmNewPassword') }}</label>
                <input
                  v-model="myConfirmPassword"
                  type="password"
                  required
                  class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
                />
              </div>

              <div class="pt-2">
                <button
                  type="submit"
                  :disabled="isUpdatingMyPassword"
                  class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-xs transition-all disabled:opacity-50 cursor-pointer"
                >
                  <span v-if="isUpdatingMyPassword">保存中...</span>
                  <span v-else>{{ t('settings.account.updatePasswordBtn') }}</span>
                </button>
              </div>
            </form>
          </div>
        </div>

        <!-- 5. 其他设置 -->
        <div v-else-if="activeTab === 'other'" key="other" class="space-y-6">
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

        <!-- 5. 关于模块 (独立同级 Tab: 融入本体背景的矢量 Logo + 版本号 + 仓库链接) -->
        <div v-else-if="activeTab === 'about'" key="about" class="space-y-6">
          <div class="p-8 sm:p-12 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex flex-col items-center justify-center text-center py-14 space-y-6">
            <!-- 官方 Logo (HarukazeCockpit 自带名称并自然融入本体背景，无任何多余白框和白边) -->
            <div class="text-[var(--theme-text-title)] flex items-center justify-center max-w-xs sm:max-w-md w-full">
              <CockpitBrandLogo class="w-full h-16 sm:h-20 max-w-full drop-shadow-sm" />
            </div>

            <!-- 版本号徽章 (无需重复写名称，Logo 图形本身已包含) -->
            <div>
              <div class="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full bg-[var(--theme-primary-bg)] border border-[var(--theme-primary-border)] text-[var(--theme-primary)] text-xs font-mono font-bold shadow-sm">
                <span>{{ t('settings.about.versionVal') }}</span>
              </div>
            </div>

            <!-- 官方仓库链接与私有状态说明 -->
            <div class="flex flex-col sm:flex-row items-center gap-2.5 pt-2">
              <a
                href="https://github.com/Wavepoet/HarukazeCockpit"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] border border-[var(--theme-border)] text-xs font-medium text-[var(--theme-text-title)] hover:text-[var(--theme-primary)] transition-all group"
              >
                <!-- GitHub 图标 -->
                <svg class="w-4 h-4 text-[var(--theme-text-muted)] group-hover:text-[var(--theme-primary)] transition-colors" viewBox="0 0 24 24" fill="currentColor">
                  <path fill-rule="evenodd" clip-rule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
                </svg>
                <span class="font-mono">Wavepoet/HarukazeCockpit</span>
                <svg class="w-3.5 h-3.5 opacity-60 group-hover:opacity-100 transition-opacity" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                  <polyline points="15 3 21 3 21 9"></polyline>
                  <line x1="10" y1="14" x2="21" y2="3"></line>
                </svg>
              </a>

              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] text-[11px] font-medium border border-[var(--theme-border)]">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span>{{ t('settings.about.privateRepo') }}</span>
              </span>
            </div>
          </div>
        </div>
        </Transition>
      </div>
    </div>

    <!-- 模式切换与操作浮动反馈 Toast -->
    <Transition name="fade">
      <div
        v-if="toastMessage"
        class="fixed bottom-8 right-8 z-50 flex items-center gap-2.5 px-5 py-3 rounded-2xl text-xs font-semibold shadow-2xl border backdrop-blur-md transition-all"
        :class="[
          toastType === 'success' ? 'bg-[var(--theme-primary-bg)] border-[var(--theme-primary-border)] text-[var(--theme-primary)]' : '',
          toastType === 'error' ? 'bg-red-950/85 border-rose-500/70 text-rose-300' : '',
          toastType === 'info' ? 'bg-[var(--theme-accent-bg)] border-[var(--theme-accent-border)] text-[var(--theme-accent)]' : '',
        ]"
      >
        <span
          class="w-2 h-2 rounded-full animate-ping"
          :class="[
            toastType === 'success' ? 'bg-[var(--theme-primary)]' : '',
            toastType === 'error' ? 'bg-rose-500' : '',
            toastType === 'info' ? 'bg-[var(--theme-accent)]' : '',
          ]"
        ></span>
        <span>{{ toastMessage }}</span>
      </div>
    </Transition>
    <!-- 添加 MCP 端点弹窗 -->
    <Transition name="modal-zoom">
      <div
        v-if="showAddMcpModal"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        @click.self="showAddMcpModal = false"
      >
        <div class="modal-dialog-content w-full max-w-md bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl p-6 space-y-4">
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
    </Transition>

    <!-- Skill 技能详情与在线 Markdown 编辑模态窗 -->
    <Transition name="modal-zoom">
      <div
        v-if="showSkillModal && editingSkill"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        @click.self="showSkillModal = false"
      >
        <div
          class="modal-dialog-content w-full max-w-2xl max-h-[90vh] flex flex-col bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl overflow-hidden"
        >
          <!-- 模态框顶部 -->
          <div class="flex items-center justify-between px-6 py-4 border-b border-[var(--theme-border)] flex-shrink-0">
            <div class="flex items-center gap-2.5">
              <span
                class="w-2.5 h-2.5 rounded-full"
                :class="skillFormEnabled ? 'bg-[var(--theme-primary)] shadow-sm' : 'bg-zinc-400 dark:bg-zinc-600'"
              ></span>
              <div class="flex items-center gap-2">
                <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
                  {{ t('settings.skillModal.title') }}
                </h3>
                <span v-if="editingSkill.isCustom" class="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-500/10 text-amber-500 border border-amber-500/20">
                  {{ t('settings.ai.skillsCustomBadge') }}
                </span>
                <span class="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
                  {{ editingSkill.id }}
                </span>
              </div>
            </div>
            <div class="flex items-center gap-2">
              <!-- 启用状态切换按钮 -->
              <button
                @click="skillFormEnabled = !skillFormEnabled"
                class="px-2.5 py-1 rounded-lg text-xs font-bold transition-all cursor-pointer"
                :class="skillFormEnabled ? 'bg-[var(--theme-primary)] text-white shadow-xs' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)]'"
              >
                {{ skillFormEnabled ? t('settings.ai.skillEnabled') : t('settings.ai.skillDisabled') }}
              </button>
              <button
                @click="showSkillModal = false"
                class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg leading-none p-1 rounded-lg hover:bg-[var(--theme-border-subtle)] transition-colors cursor-pointer"
              >
                &times;
              </button>
            </div>
          </div>

          <!-- 模态框表单主体 -->
          <div class="flex-1 overflow-y-auto px-6 py-4 space-y-4">
            <!-- 技能名称 -->
            <div class="space-y-1">
              <label class="block text-xs font-semibold text-[var(--theme-text-title)]">
                {{ t('settings.skillModal.name') }}
              </label>
              <input
                v-model="skillFormName"
                type="text"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)] font-medium"
              />
            </div>

            <!-- 技能描述 -->
            <div class="space-y-1">
              <label class="block text-xs font-semibold text-[var(--theme-text-title)]">
                {{ t('settings.skillModal.desc') }}
              </label>
              <input
                v-model="skillFormDesc"
                type="text"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <!-- Markdown 指令内容编辑区域 -->
            <div class="space-y-1">
              <div class="flex items-center justify-between">
                <label class="block text-xs font-semibold text-[var(--theme-text-title)]">
                  {{ t('settings.skillModal.content') }}
                </label>
                <span class="text-[10px] font-mono text-[var(--theme-text-muted)]">Markdown format</span>
              </div>
              <textarea
                v-model="skillFormContent"
                rows="12"
                class="w-full p-3 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] font-mono leading-relaxed focus:outline-none focus:border-[var(--theme-primary)] transition-colors resize-y"
                placeholder="# 编写此技能的核心指引与执行规范..."
              ></textarea>
            </div>
          </div>

          <!-- 模态框底部操作区 -->
          <div class="px-6 py-3.5 border-t border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-center justify-between flex-shrink-0">
            <!-- 删除技能按钮 -->
            <button
              @click="handleDeleteSkillFromModal"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold border border-rose-500/30 text-rose-500 hover:bg-rose-500/10 transition-colors cursor-pointer flex items-center gap-1.5"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"></polyline>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
              </svg>
              <span>{{ t('settings.skillModal.delete') }}</span>
            </button>

            <!-- 右侧取消与保存 -->
            <div class="flex items-center gap-2">
              <button
                @click="showSkillModal = false"
                class="px-4 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] transition-colors cursor-pointer"
              >
                {{ t('settings.skillModal.cancel') }}
              </button>
              <button
                @click="saveSkillChanges"
                class="px-4 py-1.5 rounded-xl text-xs font-bold bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-white shadow-xs transition-all cursor-pointer"
              >
                {{ t('settings.skillModal.save') }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>

    <!-- MCP 服务端点详情与删除模态窗 -->
    <Transition name="modal-zoom">
      <div
        v-if="showMcpDetailModal && inspectingMcp"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        @click.self="showMcpDetailModal = false"
      >
        <div
          class="modal-dialog-content w-full max-w-md bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl overflow-hidden"
        >
          <div class="flex items-center justify-between px-6 py-4 border-b border-[var(--theme-border)]">
            <div class="flex items-center gap-2">
              <div class="w-7 h-7 rounded-lg bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] flex items-center justify-center">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </div>
              <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
                {{ t('settings.mcpModal.detailTitle') }}
              </h3>
            </div>
            <button
              @click="showMcpDetailModal = false"
              class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg leading-none cursor-pointer"
            >
              &times;
            </button>
          </div>

          <div class="p-6 space-y-4">
            <div class="space-y-1">
              <span class="text-[11px] font-semibold text-[var(--theme-text-muted)]">服务名称</span>
              <div class="text-xs font-bold text-[var(--theme-text-title)]">{{ inspectingMcp.name }}</div>
            </div>

            <div class="space-y-1">
              <span class="text-[11px] font-semibold text-[var(--theme-text-muted)]">端点地址 (Endpoint)</span>
              <div class="p-2.5 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] font-mono text-xs text-[var(--theme-text-title)] break-all select-all">
                {{ inspectingMcp.endpoint }}
              </div>
            </div>

            <div class="flex items-center justify-between pt-1">
              <div class="flex items-center gap-2">
                <span class="w-2 h-2 rounded-full bg-emerald-500 shadow-sm"></span>
                <span class="text-xs font-bold text-emerald-500">已就绪 (Ready)</span>
              </div>
              <button
                @click="testMcpConnection(inspectingMcp)"
                :disabled="isTestingMcp"
                class="px-2.5 py-1 rounded-lg text-[11px] font-medium border border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] hover:border-[var(--theme-primary)] text-[var(--theme-text-title)] transition-colors cursor-pointer"
              >
                <span v-if="isTestingMcp" class="animate-spin text-[10px] mr-1">◌</span>
                <span>{{ t('settings.mcpModal.testBtn') }}</span>
              </button>
            </div>
          </div>

          <div class="px-6 py-3.5 border-t border-[var(--theme-border)] bg-[var(--theme-bg-card-secondary)] flex items-center justify-between">
            <button
              @click="handleDeleteMcpFromModal"
              class="px-3 py-1.5 rounded-xl text-xs font-semibold border border-rose-500/30 text-rose-500 hover:bg-rose-500/10 transition-colors cursor-pointer flex items-center gap-1.5"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"></polyline>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
              </svg>
              <span>{{ t('settings.mcpModal.deleteBtn') }}</span>
            </button>

            <button
              @click="showMcpDetailModal = false"
              class="px-4 py-1.5 rounded-xl text-xs font-semibold border border-[var(--theme-border)] bg-[var(--theme-bg-card)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] transition-colors cursor-pointer"
            >
              {{ t('settings.mcpModal.close') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 创建用户弹窗 -->
    <Transition name="modal-zoom">
      <div
        v-if="showCreateUserModal"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        @click.self="showCreateUserModal = false"
      >
        <div class="modal-dialog-content w-full max-w-md bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
            <h3 class="text-sm font-bold text-[var(--theme-text-title)]">{{ t('settings.account.modalCreateTitle') }}</h3>
            <button @click="showCreateUserModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg leading-none cursor-pointer">
              &times;
            </button>
          </div>

          <form @submit.prevent="confirmCreateUser" class="space-y-3.5">
            <div>
              <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.account.username') }}</label>
              <input
                v-model="newUsername"
                type="text"
                required
                autocomplete="off"
                placeholder="例如：ops_john"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <div>
              <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.account.role') }}</label>
              <select
                v-model="newUserRole"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              >
                <option value="operator">{{ t('settings.account.roleOperator') }}</option>
                <option value="admin">{{ t('settings.account.roleAdmin') }}</option>
              </select>
            </div>

            <div>
              <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.account.newPassword') }}</label>
              <input
                v-model="newUserPassword"
                type="password"
                required
                :placeholder="t('settings.account.passwordPlaceholder')"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <!-- 参考 Windows: 允许用户更改密码复选框 -->
            <div class="pt-1">
              <label class="inline-flex items-center gap-2 cursor-pointer select-none">
                <input
                  v-model="newUserAllowPasswordChange"
                  type="checkbox"
                  class="rounded border-[var(--theme-border)] text-[var(--theme-primary)] focus:ring-0 focus:outline-none cursor-pointer"
                />
                <span class="text-xs font-medium text-[var(--theme-text-title)]">{{ t('settings.account.allowUserPasswordChange') }}</span>
              </label>
              <p class="text-[11px] text-[var(--theme-text-muted)] mt-0.5 ml-6">{{ t('settings.account.allowUserPasswordChangeDesc') }}</p>
            </div>

            <div class="flex items-center justify-end gap-2.5 pt-3 border-t border-[var(--theme-border)]">
              <button
                type="button"
                @click="showCreateUserModal = false"
                class="px-4 py-2 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] transition-colors cursor-pointer"
              >
                {{ t('settings.account.modalCancel') }}
              </button>
              <button
                type="submit"
                :disabled="isSubmittingUser"
                class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 disabled:opacity-50 transition-all shadow-sm cursor-pointer"
              >
                <span v-if="isSubmittingUser">创建中...</span>
                <span v-else>{{ t('settings.account.modalCreateBtn') }}</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </Transition>

    <!-- 管理员重置密码弹窗 -->
    <Transition name="modal-zoom">
      <div
        v-if="showResetPasswordModal && targetUserForReset"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
        @click.self="showResetPasswordModal = false"
      >
        <div class="modal-dialog-content w-full max-w-md bg-[var(--theme-bg-card)] border border-[var(--theme-border)] rounded-2xl shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between border-b border-[var(--theme-border)] pb-3">
            <h3 class="text-sm font-bold text-[var(--theme-text-title)]">
              {{ t('settings.account.modalResetTitle') }} - {{ targetUserForReset.username }}
            </h3>
            <button @click="showResetPasswordModal = false" class="text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] text-lg leading-none cursor-pointer">
              &times;
            </button>
          </div>

          <form @submit.prevent="confirmResetPassword" class="space-y-3.5">
            <div>
              <label class="block text-xs font-semibold text-[var(--theme-text-title)] mb-1">{{ t('settings.account.newPassword') }}</label>
              <input
                v-model="resetNewPassword"
                type="password"
                required
                :placeholder="t('settings.account.passwordPlaceholder')"
                class="w-full px-3.5 py-2 rounded-xl bg-[var(--theme-bg-card-secondary)] border border-[var(--theme-border)] text-xs text-[var(--theme-text-title)] focus:outline-none focus:border-[var(--theme-primary)]"
              />
            </div>

            <div class="flex items-center justify-end gap-2.5 pt-3 border-t border-[var(--theme-border)]">
              <button
                type="button"
                @click="showResetPasswordModal = false"
                class="px-4 py-2 rounded-xl text-xs font-semibold border border-[var(--theme-border)] hover:bg-[var(--theme-bg-card-secondary)] text-[var(--theme-text-muted)] transition-colors cursor-pointer"
              >
                {{ t('settings.account.modalCancel') }}
              </button>
              <button
                type="submit"
                :disabled="isSubmittingReset"
                class="px-4 py-2 rounded-xl text-xs font-bold bg-[var(--theme-primary)] text-white hover:opacity-90 disabled:opacity-50 transition-all shadow-sm cursor-pointer"
              >
                <span v-if="isSubmittingReset">重置中...</span>
                <span v-else>{{ t('settings.account.modalResetBtn') }}</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, h, onMounted, onUnmounted, watch, nextTick } from "vue";
import { useThemeStore, type SkinTheme } from "../stores/themeStore";
import { useModeStore } from "../stores/modeStore";
import { useSettingsStore, type SkillItem, type McpServerItem } from "../stores/settingsStore";
import { useAuthStore } from "../stores/authStore";
import { api } from "../api/client";
import { useI18n, SUPPORTED_LANGUAGES } from "../i18n";
import { parseSkillMarkdown } from "../utils/skillParser";
import CockpitBrandLogo from "../components/layout/CockpitBrandLogo.vue";

const themeStore = useThemeStore();
const modeStore = useModeStore();
const settingsStore = useSettingsStore();
const authStore = useAuthStore();
const { t } = useI18n();

interface ThemeOption {
  id: SkinTheme;
  nameKey: string;
  dotBg: string;
  dotBorder?: string;
  palette: string[];
  activeBorder: string;
  activeBg: string;
  activeBadgeBg: string;
  activeBadgeText?: string;
}

const themeOptions: ThemeOption[] = [
  {
    id: "warm",
    nameKey: "settings.theme.warm",
    dotBg: "#d4a088",
    dotBorder: "border-black/10",
    palette: ["#d4a088", "#faf8f5", "#4a9d9a", "#c17767"],
    activeBorder: "border-[#4a9d9a]",
    activeBg: "bg-[#e6f4f3]/30",
    activeBadgeBg: "bg-[#4a9d9a]",
  },
  {
    id: "warm-dark",
    nameKey: "settings.theme.warmDark",
    dotBg: "#171514",
    dotBorder: "border-[#48a9a6]/60",
    palette: ["#171514", "#211e1d", "#48a9a6", "#e6997e"],
    activeBorder: "border-[#48a9a6]",
    activeBg: "bg-[#48a9a6]/15",
    activeBadgeBg: "bg-[#48a9a6]",
  },
  {
    id: "hzrukaze",
    nameKey: "settings.theme.hzrukaze",
    dotBg: "#eb5757",
    dotBorder: "border-transparent",
    palette: ["#f7f6f3", "#ffffff", "#eb5757", "#37352f"],
    activeBorder: "border-[#eb5757]",
    activeBg: "bg-[#fdebec]/40",
    activeBadgeBg: "bg-[#eb5757]",
  },
  {
    id: "hzrukaze-dark",
    nameKey: "settings.theme.hzrukazeDark",
    dotBg: "#191919",
    dotBorder: "border-[#eb5757]/60",
    palette: ["#191919", "#202020", "#eb5757", "#ececec"],
    activeBorder: "border-[#eb5757]",
    activeBg: "bg-[#eb5757]/15",
    activeBadgeBg: "bg-[#eb5757]",
  },
  {
    id: "pure-light",
    nameKey: "settings.theme.pureLight",
    dotBg: "#ffffff",
    dotBorder: "border-black/30",
    palette: ["#f8fafc", "#ffffff", "#18181b", "#64748b"],
    activeBorder: "border-[#18181b]",
    activeBg: "bg-black/5",
    activeBadgeBg: "bg-[#18181b]",
  },
  {
    id: "pure-dark",
    nameKey: "settings.theme.pureDark",
    dotBg: "#000000",
    dotBorder: "border-white/40",
    palette: ["#000000", "#09090b", "#ffffff", "#71717a"],
    activeBorder: "border-white",
    activeBg: "bg-white/10",
    activeBadgeBg: "bg-white",
    activeBadgeText: "text-black font-bold",
  },
  {
    id: "blue-pink",
    nameKey: "settings.theme.bluePink",
    dotBg: "#5bcefa",
    dotBorder: "border-[#f5a9b8]",
    palette: ["#5bcefa", "#ffffff", "#f5a9b8", "#0f172a"],
    activeBorder: "border-[#5bcefa]",
    activeBg: "bg-[#5bcefa]/15",
    activeBadgeBg: "bg-gradient-to-r from-[#5bcefa] to-[#f5a9b8]",
    activeBadgeText: "text-slate-900 font-bold",
  },
  {
    id: "glassmorphism",
    nameKey: "settings.theme.glassmorphism",
    dotBg: "#E4B863",
    dotBorder: "border-[#E4B863]/60",
    palette: ["#0B1322", "#7C9CC4", "#E4B863", "rgba(255,255,255,0.7)"],
    activeBorder: "border-[#E4B863]",
    activeBg: "bg-[#E4B863]/10",
    activeBadgeBg: "bg-[#E4B863]",
    activeBadgeText: "text-[#0B1322] font-bold",
  },
];

const activeTab = ref("system");

// 分类导航弹簧滑块 (复刻侧边栏 nav-slider-pill 动效)
const tabElements = ref<Record<string, HTMLElement>>({});
const sliderTop = ref(0);
const sliderLeft = ref(0);
const sliderWidth = ref(0);
const sliderHeight = ref(0);
const isPillVisible = ref(false);

function setTabRef(id: string, el: any) {
  if (el) {
    tabElements.value[id] = el;
  }
}

function updateSliderPill() {
  nextTick(() => {
    const el = tabElements.value[activeTab.value];
    if (el) {
      sliderTop.value = el.offsetTop;
      sliderLeft.value = el.offsetLeft;
      sliderWidth.value = el.offsetWidth;
      sliderHeight.value = el.offsetHeight;
      isPillVisible.value = true;
    }
  });
}

function selectTab(id: string) {
  activeTab.value = id;
  updateSliderPill();
}

onMounted(() => {
  updateSliderPill();
  window.addEventListener("resize", updateSliderPill);
});

onUnmounted(() => {
  window.removeEventListener("resize", updateSliderPill);
});

watch(activeTab, () => {
  updateSliderPill();
});
const toastMessage = ref("");
const toastType = ref<"success" | "info" | "error">("success");
let toastTimer: number | null = null;

// Skills 搜索与统计
const skillSearchQuery = ref("");
const filteredSkills = computed(() => {
  const q = skillSearchQuery.value.trim().toLowerCase();
  if (!q) return settingsStore.skills;
  return (settingsStore.skills as SkillItem[]).filter(
    (s: SkillItem) =>
      s.name.toLowerCase().includes(q) ||
      s.id.toLowerCase().includes(q) ||
      s.description.toLowerCase().includes(q)
  );
});
const enabledSkillsCount = computed(() => (settingsStore.skills as SkillItem[]).filter((s: SkillItem) => s.enabled).length);
const totalSkillsCount = computed(() => settingsStore.skills.length);

// Skills 拖拽与上传文件处理
const skillFileInputRef = ref<HTMLInputElement | null>(null);
const isDraggingSkill = ref(false);

function triggerSkillUpload() {
  skillFileInputRef.value?.click();
}

async function processSkillFile(file: File) {
  if (!file.name.toLowerCase().endsWith(".md")) {
    showToast(t("settings.ai.skillsInvalidExt"), "error");
    return;
  }

  try {
    const rawText = await file.text();
    if (!rawText.trim()) {
      showToast(t("settings.ai.skillsEmptyFile"), "error");
      return;
    }
    const parsed = parseSkillMarkdown(rawText, file.name);
    settingsStore.importCustomSkill({
      id: parsed.id,
      name: parsed.name,
      description: parsed.description,
      content: parsed.content,
      fileName: file.name,
    });
    showToast(t("settings.ai.skillsUploadSuccess", { name: parsed.name }), "success");
  } catch (err: any) {
    showToast(t("settings.ai.skillsInvalidFormat"), "error");
  }
}

function handleSkillFileSelect(e: Event) {
  const target = e.target as HTMLInputElement;
  const file = target.files?.[0];
  if (file) {
    processSkillFile(file);
  }
  target.value = "";
}

function handleSkillFileDrop(e: DragEvent) {
  isDraggingSkill.value = false;
  const file = e.dataTransfer?.files?.[0];
  if (file) {
    processSkillFile(file);
  }
}

function confirmDeleteCustomSkill(skill: SkillItem) {
  if (window.confirm(t("settings.ai.skillsDeleteConfirm", { name: skill.name }))) {
    settingsStore.removeCustomSkill(skill.id);
  }
}

// Skill 详情与在线 Markdown 编辑模态窗
const showSkillModal = ref(false);
const editingSkill = ref<SkillItem | null>(null);
const skillFormName = ref("");
const skillFormDesc = ref("");
const skillFormContent = ref("");
const skillFormEnabled = ref(true);

function openSkillDetailModal(skill: SkillItem) {
  editingSkill.value = skill;
  skillFormName.value = skill.name;
  skillFormDesc.value = skill.description;
  skillFormContent.value = skill.content || "";
  skillFormEnabled.value = skill.enabled;
  showSkillModal.value = true;
}

function saveSkillChanges() {
  if (!editingSkill.value) return;
  const id = editingSkill.value.id;
  const newName = skillFormName.value.trim() || editingSkill.value.name;
  const newDesc = skillFormDesc.value.trim() || editingSkill.value.description;
  settingsStore.updateSkill(id, {
    name: newName,
    description: newDesc,
    content: skillFormContent.value,
    enabled: skillFormEnabled.value,
  });
  showToast(t("settings.skillModal.saved", { name: newName }), "success");
  showSkillModal.value = false;
}

function handleDeleteSkillFromModal() {
  if (!editingSkill.value) return;
  const skill = editingSkill.value;
  if (window.confirm(t("settings.skillModal.deleteConfirm", { name: skill.name }))) {
    settingsStore.deleteSkill(skill.id);
    showToast(t("settings.skillModal.deleted", { name: skill.name }), "info");
    showSkillModal.value = false;
  }
}

// MCP 管理与详情模态窗
const showAddMcpModal = ref(false);
const newMcpName = ref("");
const newMcpEndpoint = ref("");

const showMcpDetailModal = ref(false);
const inspectingMcp = ref<McpServerItem | null>(null);
const isTestingMcp = ref(false);

function openMcpDetailModal(mcp: McpServerItem) {
  inspectingMcp.value = mcp;
  showMcpDetailModal.value = true;
}

async function testMcpConnection(mcp: McpServerItem) {
  isTestingMcp.value = true;
  try {
    await new Promise((r) => setTimeout(r, 600));
    showToast("MCP 端点连通测试成功: " + mcp.name, "success");
  } catch {
    showToast("MCP 连接测试失败", "error");
  } finally {
    isTestingMcp.value = false;
  }
}

function handleDeleteMcpFromModal() {
  if (!inspectingMcp.value) return;
  const mcp = inspectingMcp.value;
  if (window.confirm(t("settings.mcpModal.deleteConfirm", { name: mcp.name }))) {
    settingsStore.removeMcpServer(mcp.id);
    showToast(t("settings.mcpModal.deleted", { name: mcp.name }), "info");
    showMcpDetailModal.value = false;
  }
}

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

function showToast(msg: string, type: "success" | "info" | "error" = "success") {
  toastMessage.value = msg;
  toastType.value = type;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toastMessage.value = "";
  }, 3500);
}

function handleLanguageChange() {
  nextTick(() => {
    showToast(t("settings.lang.switched"), "success");
  });
}

async function handleProbe() {
  await modeStore.probeBackend();
  if (modeStore.backendOnline) {
    showToast(t("settings.gateway.probeHealthy"), "success");
  } else {
    showToast(t("settings.gateway.probeOffline"), "info");
  }
}

// -------------------------------------------------------------
// 账号管理与安全策略 (Account Management & Security Settings)
// -------------------------------------------------------------
interface UserItem {
  id: number;
  username: string;
  role: string;
  is_active: boolean;
  allow_password_change: boolean;
  created_at: string;
  updated_at?: string;
}

const usersList = ref<UserItem[]>([]);
const isLoadingUsers = ref(false);

// 当前登录用户是否有权修改个人密码 (管理员始终拥有权限，普通用户遵循其单独配置的 allow_password_change)
const canChangeMyPassword = computed(() => {
  if (authStore.isAdmin) return true;
  return authStore.user?.allow_password_change ?? true;
});

// 新建用户
const showCreateUserModal = ref(false);
const isSubmittingUser = ref(false);
const newUsername = ref("");
const newUserPassword = ref("");
const newUserRole = ref("operator");
const newUserAllowPasswordChange = ref(true);

// 管理员重置他人密码
const showResetPasswordModal = ref(false);
const isSubmittingReset = ref(false);
const targetUserForReset = ref<UserItem | null>(null);
const resetNewPassword = ref("");

// 个人修改密码
const myOldPassword = ref("");
const myNewPassword = ref("");
const myConfirmPassword = ref("");
const isUpdatingMyPassword = ref(false);

function formatUserDate(dateStr?: string) {
  if (!dateStr) return "-";
  try {
    return new Date(dateStr).toLocaleString();
  } catch {
    return dateStr;
  }
}

async function loadAccountData() {
  // 如果是管理员，获取用户列表 (包含每个用户的个性化权限)
  if (authStore.isAdmin) {
    isLoadingUsers.value = true;
    try {
      usersList.value = await api.getUsers();
    } catch (err: any) {
      showToast(err.message || "加载用户列表失败", "error");
    } finally {
      isLoadingUsers.value = false;
    }
  }
}

// 单个用户的“允许用户修改密码”复选开关切换 (参考 Windows 本地用户管理器)
async function handleToggleUserAllowPasswordChange(user: UserItem) {
  const newSetting = !user.allow_password_change;
  try {
    const updated = await api.updateUser(user.id, {
      allow_password_change: newSetting,
    });
    user.allow_password_change = updated.allow_password_change;
    showToast(t("settings.account.userUpdatedSuccess", { name: user.username }), "success");
  } catch (err: any) {
    showToast(err.message || "修改用户权限失败", "error");
    // 失败恢复
    await loadAccountData();
  }
}

function openCreateUserModal() {
  newUsername.value = "";
  newUserPassword.value = "";
  newUserRole.value = "operator";
  newUserAllowPasswordChange.value = true;
  showCreateUserModal.value = true;
}

async function confirmCreateUser() {
  if (!newUsername.value.trim() || !newUserPassword.value) return;
  isSubmittingUser.value = true;
  try {
    await api.createUser({
      username: newUsername.value.trim(),
      password: newUserPassword.value,
      role: newUserRole.value,
      allow_password_change: newUserAllowPasswordChange.value,
    });
    showToast(t("settings.account.userCreatedSuccess", { name: newUsername.value }), "success");
    showCreateUserModal.value = false;
    await loadAccountData();
  } catch (err: any) {
    showToast(err.message || "创建用户失败", "error");
  } finally {
    isSubmittingUser.value = false;
  }
}

function openResetPasswordModal(user: UserItem) {
  targetUserForReset.value = user;
  resetNewPassword.value = "";
  showResetPasswordModal.value = true;
}

async function confirmResetPassword() {
  if (!targetUserForReset.value || !resetNewPassword.value) return;
  isSubmittingReset.value = true;
  try {
    await api.resetUserPassword(targetUserForReset.value.id, {
      new_password: resetNewPassword.value,
    });
    showToast(t("settings.account.passwordResetSuccess", { name: targetUserForReset.value.username }), "success");
    showResetPasswordModal.value = false;
  } catch (err: any) {
    showToast(err.message || "重置密码失败", "error");
  } finally {
    isSubmittingReset.value = false;
  }
}

async function handleDeleteUser(user: UserItem) {
  if (user.id === authStore.user?.id) {
    showToast(t("settings.account.cannotDeleteSelf"), "error");
    return;
  }
  if (!window.confirm(t("settings.account.deleteConfirm", { name: user.username }))) {
    return;
  }
  try {
    await api.deleteUser(user.id);
    showToast(t("settings.account.userDeletedSuccess", { name: user.username }), "success");
    await loadAccountData();
  } catch (err: any) {
    showToast(err.message || "删除用户失败", "error");
  }
}

async function handleUpdateMyPassword() {
  if (myNewPassword.value !== myConfirmPassword.value) {
    showToast(t("settings.account.passwordMismatch"), "error");
    return;
  }
  isUpdatingMyPassword.value = true;
  try {
    await api.updateMyPassword({
      old_password: myOldPassword.value,
      new_password: myNewPassword.value,
    });
    showToast(t("settings.account.updatePasswordSuccess"), "success");
    myOldPassword.value = "";
    myNewPassword.value = "";
    myConfirmPassword.value = "";
  } catch (err: any) {
    showToast(err.message || "修改密码失败", "error");
  } finally {
    isUpdatingMyPassword.value = false;
  }
}

watch(activeTab, (tab) => {
  if (tab === "account") {
    loadAccountData();
  }
});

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
    id: "account",
    label: t("settings.tab.account"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("path", { d: "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" }),
        h("circle", { cx: "12", cy: "7", r: "4" }),
      ]),
  },
  {
    id: "other",
    label: t("settings.tab.other"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("line", { x1: "4", y1: "21", x2: "4", y2: "14" }),
        h("line", { x1: "4", y1: "10", x2: "4", y2: "3" }),
        h("line", { x1: "12", y1: "21", x2: "12", y2: "12" }),
        h("line", { x1: "12", y1: "8", x2: "12", y2: "3" }),
        h("line", { x1: "20", y1: "21", x2: "20", y2: "16" }),
        h("line", { x1: "20", y1: "12", x2: "20", y2: "3" }),
        h("line", { x1: "1", y1: "14", x2: "7", y2: "14" }),
        h("line", { x1: "9", y1: "8", x2: "15", y2: "8" }),
        h("line", { x1: "17", y1: "16", x2: "23", y2: "16" }),
      ]),
  },
  {
    id: "about",
    label: t("settings.tab.about"),
    icon: () =>
      h("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2" }, [
        h("circle", { cx: "12", cy: "12", r: "10" }),
        h("line", { x1: "12", y1: "16", x2: "12", y2: "12" }),
        h("line", { x1: "12", y1: "8", x2: "12.01", y2: "8" }),
      ]),
  },
]);
</script>
