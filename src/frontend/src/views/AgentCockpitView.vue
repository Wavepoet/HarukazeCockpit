<template>
  <div class="h-full w-full flex overflow-hidden relative bg-[var(--theme-bg-main)]">
    <!-- 1. 左侧会话历史抽屉 (Session History Drawer) -->
    <aside
      class="session-history-drawer border-r border-[var(--theme-border)] bg-[var(--theme-bg-sidebar)] flex flex-col flex-shrink-0 z-20 overflow-hidden"
      :class="isDrawerOpen ? 'w-64 md:w-72' : 'w-0 border-r-0'"
    >
      <div class="w-64 md:w-72 flex flex-col h-full flex-shrink-0">
        <!-- 抽屉头部: 新建会话按钮与收起图标 -->
        <div class="p-3.5 border-b border-[var(--theme-border)] flex items-center justify-between gap-2">
        <button
          @click="handleNewChat"
          class="flex-1 flex items-center justify-center gap-2 py-2 px-3 rounded-xl bg-[var(--theme-primary)] hover:bg-[var(--theme-primary-hover)] text-[var(--theme-primary-text)] text-xs font-semibold shadow-sm transition-all active:scale-[0.98]"
          :title="t('cockpit.session.new')"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          <span>{{ t('cockpit.session.new') }}</span>
        </button>

        <button
          @click="toggleDrawer"
          class="p-2 rounded-xl border border-[var(--theme-border)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] hover:bg-[var(--theme-bg-card)] transition-colors"
          :title="t('cockpit.session.collapse')"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
            <line x1="9" y1="3" x2="9" y2="21"></line>
          </svg>
        </button>
      </div>

      <!-- 抽屉内容: 时间分组列表 -->
      <div class="flex-1 overflow-y-auto p-2.5 flex flex-col gap-4 text-xs">
        <!-- 空状态 -->
        <div v-if="chatStore.sessions.length === 0" class="p-6 text-center text-[var(--theme-text-muted)] select-none">
          <p class="text-xs">{{ t('cockpit.session.empty') }}</p>
        </div>

        <!-- 分组: 今天 -->
        <div v-if="groupedSessions.today.length > 0" class="flex flex-col gap-1">
          <div class="px-2 py-1 text-[11px] font-bold tracking-wider uppercase text-[var(--theme-text-muted)]">
            {{ t('cockpit.session.today') }}
          </div>
          <div
            v-for="s in groupedSessions.today"
            :key="s.id"
            @click="chatStore.selectSession(s.id)"
            class="group relative flex items-center justify-between p-2 rounded-xl cursor-pointer transition-all border"
            :class="chatStore.activeSessionId === s.id
              ? 'bg-[var(--theme-bg-card)] border-[var(--theme-border)] text-[var(--theme-text-title)] shadow-sm font-medium'
              : 'border-transparent text-[var(--theme-text-body)] hover:bg-[var(--theme-bg-card)]/50'"
          >
            <!-- 标题展示与内联编辑 -->
            <div class="flex items-center gap-2 flex-1 min-w-0 pr-1">
              <svg width="13" height="13" class="flex-shrink-0 opacity-60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
              </svg>
              <input
                v-if="editingSessionId === s.id"
                v-model="editingTitle"
                @click.stop
                @keydown.enter.stop="saveRename(s.id)"
                @keydown.esc.stop="cancelRename"
                @blur="saveRename(s.id)"
                type="text"
                class="w-full text-xs px-1.5 py-0.5 rounded bg-[var(--theme-bg-main)] border border-[var(--theme-primary)] text-[var(--theme-text-title)] focus:outline-none"
                autofocus
              />
              <span v-else class="truncate text-xs">{{ s.title }}</span>
            </div>

            <!-- 操作按钮组 (Hover 显现) -->
            <div v-if="editingSessionId !== s.id" class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click.stop="startRename(s)"
                class="p-1 hover:text-[var(--theme-primary)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.rename')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                  <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                </svg>
              </button>
              <button
                @click.stop="confirmDelete(s.id)"
                class="p-1 hover:text-[var(--theme-danger)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.delete')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6"></polyline>
                  <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
              </button>
            </div>
          </div>
        </div>

        <!-- 分组: 昨天 -->
        <div v-if="groupedSessions.yesterday.length > 0" class="flex flex-col gap-1">
          <div class="px-2 py-1 text-[11px] font-bold tracking-wider uppercase text-[var(--theme-text-muted)]">
            {{ t('cockpit.session.yesterday') }}
          </div>
          <div
            v-for="s in groupedSessions.yesterday"
            :key="s.id"
            @click="chatStore.selectSession(s.id)"
            class="group relative flex items-center justify-between p-2 rounded-xl cursor-pointer transition-all border"
            :class="chatStore.activeSessionId === s.id
              ? 'bg-[var(--theme-bg-card)] border-[var(--theme-border)] text-[var(--theme-text-title)] shadow-sm font-medium'
              : 'border-transparent text-[var(--theme-text-body)] hover:bg-[var(--theme-bg-card)]/50'"
          >
            <div class="flex items-center gap-2 flex-1 min-w-0 pr-1">
              <svg width="13" height="13" class="flex-shrink-0 opacity-60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
              </svg>
              <input
                v-if="editingSessionId === s.id"
                v-model="editingTitle"
                @click.stop
                @keydown.enter.stop="saveRename(s.id)"
                @keydown.esc.stop="cancelRename"
                @blur="saveRename(s.id)"
                type="text"
                class="w-full text-xs px-1.5 py-0.5 rounded bg-[var(--theme-bg-main)] border border-[var(--theme-primary)] text-[var(--theme-text-title)] focus:outline-none"
                autofocus
              />
              <span v-else class="truncate text-xs">{{ s.title }}</span>
            </div>
            <div v-if="editingSessionId !== s.id" class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click.stop="startRename(s)"
                class="p-1 hover:text-[var(--theme-primary)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.rename')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                  <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                </svg>
              </button>
              <button
                @click.stop="confirmDelete(s.id)"
                class="p-1 hover:text-[var(--theme-danger)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.delete')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6"></polyline>
                  <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
              </button>
            </div>
          </div>
        </div>

        <!-- 分组: 更早 -->
        <div v-if="groupedSessions.earlier.length > 0" class="flex flex-col gap-1">
          <div class="px-2 py-1 text-[11px] font-bold tracking-wider uppercase text-[var(--theme-text-muted)]">
            {{ t('cockpit.session.earlier') }}
          </div>
          <div
            v-for="s in groupedSessions.earlier"
            :key="s.id"
            @click="chatStore.selectSession(s.id)"
            class="group relative flex items-center justify-between p-2 rounded-xl cursor-pointer transition-all border"
            :class="chatStore.activeSessionId === s.id
              ? 'bg-[var(--theme-bg-card)] border-[var(--theme-border)] text-[var(--theme-text-title)] shadow-sm font-medium'
              : 'border-transparent text-[var(--theme-text-body)] hover:bg-[var(--theme-bg-card)]/50'"
          >
            <div class="flex items-center gap-2 flex-1 min-w-0 pr-1">
              <svg width="13" height="13" class="flex-shrink-0 opacity-60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
              </svg>
              <input
                v-if="editingSessionId === s.id"
                v-model="editingTitle"
                @click.stop
                @keydown.enter.stop="saveRename(s.id)"
                @keydown.esc.stop="cancelRename"
                @blur="saveRename(s.id)"
                type="text"
                class="w-full text-xs px-1.5 py-0.5 rounded bg-[var(--theme-bg-main)] border border-[var(--theme-primary)] text-[var(--theme-text-title)] focus:outline-none"
                autofocus
              />
              <span v-else class="truncate text-xs">{{ s.title }}</span>
            </div>
            <div v-if="editingSessionId !== s.id" class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click.stop="startRename(s)"
                class="p-1 hover:text-[var(--theme-primary)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.rename')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                  <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                </svg>
              </button>
              <button
                @click.stop="confirmDelete(s.id)"
                class="p-1 hover:text-[var(--theme-danger)] rounded hover:bg-black/5 dark:hover:bg-white/10"
                :title="t('cockpit.session.delete')"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6"></polyline>
                  <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
      </div>
    </aside>

    <!-- 2. 右侧主体对话工作区 (Main Chat Container) -->
    <div class="flex-1 flex flex-col h-full overflow-hidden relative">
      <!-- 顶部轻量状态条 (抽屉切换与当前会话标题) -->
      <div class="px-4 py-2 border-b border-[var(--theme-border)] flex items-center justify-between text-xs bg-[var(--theme-bg-card)]/50 backdrop-blur-sm z-10 flex-shrink-0">
        <div class="flex items-center gap-2.5">
          <button
            v-if="!isDrawerOpen"
            @click="toggleDrawer"
            class="p-1.5 rounded-lg border border-[var(--theme-border)] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] hover:bg-[var(--theme-bg-card)] transition-colors"
            :title="t('cockpit.session.expand')"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
              <line x1="9" y1="3" x2="9" y2="21"></line>
            </svg>
          </button>
          <div class="flex items-center gap-2 font-medium text-[var(--theme-text-title)]">
            <span>{{ currentSessionTitle }}</span>
            <span v-if="chatStore.messages.length > 0" class="text-[10px] px-1.5 py-0.5 rounded-full bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]">
              {{ chatStore.messages.length }}
            </span>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <!-- 多 Agent 协同流程图按键 (对照流程图.dio 随时展开/折叠，执行中高亮跳动) -->
          <button
            @click="chatStore.isOrchestrationDrawerOpen = !chatStore.isOrchestrationDrawerOpen"
            class="px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all shadow-sm active:scale-95"
            :class="chatStore.isOrchestrationDrawerOpen
              ? 'bg-[var(--theme-primary)] text-[var(--theme-primary-text)] ring-2 ring-[var(--theme-primary)]/30'
              : 'bg-[var(--theme-bg-card)] border border-[var(--theme-border)] text-[var(--theme-text-title)] hover:bg-[var(--theme-bg-card-secondary)]'"
            title="查看多 Agent 协同流程图"
          >
            <span
              class="w-2 h-2 rounded-full"
              :class="chatStore.isTyping ? 'bg-emerald-500 animate-ping' : (chatStore.messages.length > 0 ? 'bg-emerald-500' : 'bg-neutral-400')"
            ></span>
            <span>协同流程图</span>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" class="transition-transform duration-300" :class="{ 'rotate-180': chatStore.isOrchestrationDrawerOpen }">
              <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
          </button>
        </div>
      </div>

      <!-- 核心工作区: 左侧居中会话区 + 右侧协同作战室抽屉 (flex-row 水平排列) -->
      <div class="flex-1 flex flex-row min-h-0 overflow-hidden relative">
        <!-- 会话流展示区 (可滚动，940px 居中流 + 底部交互舱) -->
        <div class="flex-1 h-full min-h-0 flex flex-col overflow-hidden">
          <div class="agent-chat-layout">
            <div ref="streamRef" class="chat-stream-container" @click="handleStreamClick">
          <!-- 空会话就绪态 (Live 模式默认无伪造聊天记录) -->
          <div v-if="chatStore.messages.length === 0" class="h-full flex flex-col items-center justify-center text-center p-8 max-w-lg mx-auto select-none my-auto">
            <div class="w-16 h-16 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] flex items-center justify-center mb-4 shadow-sm hover:scale-105 transition-all">
              <svg viewBox="0 0 102.2 113.6" class="w-9 h-10" aria-label="hzrukaze Logo">
                <g fill="var(--theme-logo-color)">
                  <path
                    d="M98.5,21.8C98.4,21.7,98.2,21.6,98.1,21.5C97.3,20.9,96.4,20.4,95.5,20.1C93.7,19.4,91.6,19.3,89.7,19.8L27.5,36.1L27.5,83.6L23.2,84.7L23.2,32.2L88.8,16.1L82.6,12.5L18.2,28.3L18.2,86L13.7,87.2L13.7,25.4L77.7,9.7L71.5,6L8.7,21.5L8.7,88C8,87.8,7.4,87.5,6.8,87.1C5.7,86.2,5,84.9,5,83.4L5,19L67.5,3.6L61.3,0L0,15.1L0,83.4C0,86.5,1.4,89.3,3.8,91.1C5.5,92.4,7.6,93.1,9.7,93.1C10.5,93.1,11.4,93,12.2,92.8L74.3,76.5L74.3,29L78.6,27.9L78.6,79.5L11,96.1L16.7,99.9L83.8,83.4L83.8,26.5L88.3,25.3L88.3,86.3L21.2,102.8L26.8,106.6L93.3,90.3L93.3,24.6C94,24.7,94.6,25,95.2,25.5C96.4,26.4,97.1,27.8,97.1,29.3L97.1,93.7L31.6,109.8L37.3,113.6L102.2,97.6L102.2,29.2C101.9,26.4,100.7,23.7,98.5,21.8ZM32.5,82.3L32.5,40L69.3,30.3L69.3,72.6L32.5,82.3Z"
                  />
                  <path
                    transform="matrix(0.5544 0 0 0.5544 -115.11 -118.59)"
                    stroke="var(--theme-logo-color)"
                    stroke-width="0.149"
                    d="M301.69 306.06Q301.69 295.91 301.69 285.75 301.69 285.75 301.69 285.75 313.64 282.64 325.58 279.54 325.58 310.29 325.58 341.04 313.64 344.14 301.69 347.25 301.69 337.1 301.69 326.94 299.39 327.53 297.1 328.13 297.1 338.29 297.1 348.44 285.16 351.54 273.2 354.65 273.2 323.9 273.2 293.15 285.16 290.04 297.1 286.94 297.1 297.1 297.1 307.25 299.39 306.65 301.69 306.06 301.69 306.06 301.69 306.06"
                  />
                </g>
              </svg>
            </div>
            <h2 class="text-base font-bold text-[var(--theme-text-title)]">{{ t('cockpit.readyTitle') }}</h2>
            <p class="text-xs text-[var(--theme-text-muted)] mt-1.5 leading-relaxed">
              {{ settingsStore.agentMode === 'single' ? t('cockpit.readySingle') : t('cockpit.readyDual') }}
              {{ t('cockpit.readyLive') }}
            </p>
          </div>

          <!-- 消息流 -->
          <div
            v-for="msg in chatStore.messages"
            :key="msg.id"
            class="animate-msg-enter"
          >
            <!-- 用户提问消息 -->
            <div v-if="msg.role === 'user'" class="chat-row justify-end">
              <div class="flex flex-col items-end max-w-[85%] group">
                <div class="user-msg-box">
                  {{ msg.content }}
                </div>
                <div class="flex items-center gap-1.5 mt-1 mr-1 text-xs">
                  <button
                    @click="copyText(msg.content, msg.id)"
                    class="opacity-0 group-hover:opacity-100 focus:opacity-100 transition-opacity px-1.5 py-0.5 rounded text-[11px] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] hover:bg-black/5 dark:hover:bg-white/10 flex items-center gap-1 cursor-pointer"
                    :class="{ '!opacity-100 !text-emerald-500': copiedId === msg.id }"
                    :title="copiedId === msg.id ? t('cockpit.copied') : t('cockpit.copy')"
                  >
                    <svg v-if="copiedId !== msg.id" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                      <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                    </svg>
                    <svg v-else width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                    <span>{{ copiedId === msg.id ? t('cockpit.copied') : t('cockpit.copy') }}</span>
                  </button>
                  <span v-if="msg.timestamp" class="text-[10px] text-[var(--theme-text-muted)] opacity-60">{{ msg.timestamp }}</span>
                </div>
              </div>
            </div>

            <!-- Agent 响应卡片 -->
            <div v-else class="chat-row">
              <div class="agent-response-card">
                <!-- 头部身份与时戳 -->
                <div class="agent-card-header">
                  <div class="agent-identity">
                    <span
                      class="warm-tag"
                      :class="msg.agentType === 'unified' ? 'warm-tag-teal' : (msg.agentType === 'net' ? 'warm-tag-teal' : 'warm-tag-golden')"
                    >
                      {{ msg.agentName || (msg.agentType === 'unified' ? t('cockpit.role.unified') : (msg.agentType === 'net' ? t('cockpit.role.net') : t('cockpit.role.svr'))) }}
                    </span>
                    <span v-if="msg.targetDevice" class="warm-tag warm-tag-neutral">
                      {{ msg.targetDevice }}
                    </span>
                  </div>
                  <div class="flex items-center gap-2.5">
                    <button
                      v-if="msg.content"
                      @click="copyText(msg.content, msg.id)"
                      class="agent-copy-btn px-2 py-0.5 rounded-lg text-xs font-medium text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] hover:bg-black/5 dark:hover:bg-white/10 transition-all flex items-center gap-1.5 cursor-pointer"
                      :class="{ '!text-emerald-500 font-semibold': copiedId === msg.id }"
                      :title="copiedId === msg.id ? t('cockpit.copied') : t('cockpit.copy')"
                    >
                      <svg v-if="copiedId !== msg.id" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                      </svg>
                      <svg v-else width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="20 6 9 17 4 12"></polyline>
                      </svg>
                      <span>{{ copiedId === msg.id ? t('cockpit.copied') : t('cockpit.copy') }}</span>
                    </button>
                    <div class="card-timestamp">{{ msg.timestamp }}</div>
                  </div>
                </div>

                <!-- 工具调用步骤折叠卡片 (Tool Calling ReAct Steps) -->
                <div v-if="msg.toolSteps && msg.toolSteps.length > 0" class="my-3 flex flex-col gap-2">
                  <div
                    v-for="(step, sIdx) in msg.toolSteps"
                    :key="step.tool_call_id || sIdx"
                    class="rounded-xl border border-[var(--theme-border)] bg-[var(--theme-bg-card)] overflow-hidden transition-all text-xs"
                  >
                    <!-- 折叠头部 -->
                    <div
                      @click="toggleToolStep(step)"
                      class="flex items-center justify-between px-3.5 py-2.5 bg-[var(--theme-bg-card)] hover:bg-[var(--theme-bg-card-secondary)]/50 cursor-pointer select-none transition-colors border-b border-transparent"
                      :class="{ 'border-[var(--theme-border)]': isStepExpanded(step) }"
                    >
                      <div class="flex items-center gap-2.5 min-w-0">
                        <span class="w-5 h-5 rounded-md flex items-center justify-center bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] flex-shrink-0">
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path>
                          </svg>
                        </span>
                        <div class="flex items-center gap-2 truncate">
                          <span class="font-semibold text-[var(--theme-text-title)]">{{ getToolDisplayName(step.name) }}</span>
                          <span v-if="step.arguments?.command" class="font-mono text-[11px] px-1.5 py-0.5 rounded bg-[var(--theme-bg-terminal)] text-[var(--theme-text-code)] truncate max-w-[280px]">
                            {{ step.arguments.command }}
                          </span>
                        </div>
                      </div>

                      <div class="flex items-center gap-2 flex-shrink-0">
                        <span
                          v-if="step.status === 'running'"
                          class="px-2 py-0.5 rounded-full text-[10px] font-medium bg-blue-500/10 text-blue-500 flex items-center gap-1.5"
                        >
                          <span class="w-1.5 h-1.5 rounded-full bg-blue-500 animate-ping"></span>
                          执行中...
                        </span>
                        <span
                          v-else-if="step.status === 'error'"
                          class="px-2 py-0.5 rounded-full text-[10px] font-medium bg-red-500/10 text-red-500"
                        >
                          执行失败
                        </span>
                        <span
                          v-else
                          class="px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/10 text-emerald-500"
                        >
                          ✓ 执行完成
                        </span>
                        <svg
                          width="12"
                          height="12"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          stroke-width="2"
                          class="text-[var(--theme-text-muted)] transition-transform duration-200"
                          :class="{ 'rotate-180': isStepExpanded(step) }"
                        >
                          <polyline points="6 9 12 15 18 9"></polyline>
                        </svg>
                      </div>
                    </div>

                    <!-- 折叠内容 -->
                    <div v-show="isStepExpanded(step)" class="p-3 bg-[var(--theme-bg-card)]/40 space-y-2.5">
                      <!-- 入参摘要 -->
                      <div v-if="step.arguments && Object.keys(step.arguments).length > 0" class="text-[11px] text-[var(--theme-text-muted)]">
                        <div class="font-medium text-[var(--theme-text-title)] mb-1">调用参数:</div>
                        <pre class="p-2 rounded bg-[var(--theme-bg-card-secondary)] overflow-x-auto font-mono text-[11px] text-[var(--theme-text-body)]">{{ JSON.stringify(step.arguments, null, 2) }}</pre>
                      </div>

                      <!-- 终端输出详情 (stdout / error / delegated / json) -->
                      <div v-if="step.result" class="text-[11px]">
                        <div class="flex items-center justify-between mb-1">
                          <span class="font-medium text-[var(--theme-text-title)]">执行结果 / 终端输出:</span>
                          <button
                            v-if="step.result.stdout || step.result.delegated_result"
                            @click.stop="copyText(step.result.stdout || step.result.delegated_result || '', 'step_' + (step.tool_call_id || sIdx))"
                            class="text-[10px] text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] flex items-center gap-1 cursor-pointer transition-colors"
                            :title="copiedId === 'step_' + (step.tool_call_id || sIdx) ? t('cockpit.copied') : t('cockpit.copy')"
                          >
                            <svg v-if="copiedId !== 'step_' + (step.tool_call_id || sIdx)" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                            </svg>
                            <svg v-else width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="text-emerald-500">
                              <polyline points="20 6 9 17 4 12"></polyline>
                            </svg>
                            <span :class="{ 'text-emerald-500 font-semibold': copiedId === 'step_' + (step.tool_call_id || sIdx) }">
                              {{ copiedId === 'step_' + (step.tool_call_id || sIdx) ? t('cockpit.copied') : t('cockpit.copy') }}
                            </span>
                          </button>
                        </div>
                        <div v-if="step.result.stdout" class="rounded-lg overflow-hidden border border-black/10 bg-[var(--theme-bg-terminal)] text-white font-mono p-2.5 text-xs overflow-x-auto max-h-60 leading-relaxed">
                          <pre class="text-[var(--theme-text-code)] whitespace-pre-wrap select-text cursor-text">{{ step.result.stdout }}</pre>
                        </div>
                        <div v-else-if="step.result.error" class="p-2.5 rounded-lg bg-[var(--theme-danger-bg)] border border-[var(--theme-danger-border)] text-[var(--theme-danger)] text-xs">
                          {{ step.result.error }}
                        </div>
                        <div v-else-if="step.result.delegated_result" class="p-2.5 rounded-lg bg-[var(--theme-bg-card-secondary)] text-xs leading-relaxed">
                          <div class="font-medium text-[var(--theme-text-title)] mb-1">专家响应:</div>
                          <div class="whitespace-pre-wrap font-sans text-[var(--theme-text-body)]">{{ step.result.delegated_result }}</div>
                        </div>
                        <pre v-else class="p-2 rounded bg-[var(--theme-bg-card-secondary)] overflow-x-auto font-mono text-[11px] text-[var(--theme-text-body)]">{{ JSON.stringify(step.result, null, 2) }}</pre>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- 变更工单卡片 (Change Ticket Cards) -->
                <div v-if="msg.tickets && msg.tickets.length > 0" class="my-3 flex flex-col gap-2.5">
                  <div
                    v-for="ticket in msg.tickets"
                    :key="ticket.trace_id"
                    class="p-4 rounded-xl border border-amber-500/30 bg-amber-500/5 shadow-sm transition-all"
                  >
                    <div class="flex items-center justify-between pb-2 border-b border-amber-500/20">
                      <div class="flex items-center gap-2">
                        <span class="w-6 h-6 rounded-lg bg-amber-500/20 text-amber-500 flex items-center justify-center font-bold text-xs">
                          📋
                        </span>
                        <span class="font-bold text-xs text-[var(--theme-text-title)]">
                          生产变更工单
                        </span>
                      </div>
                      <span
                        class="px-2 py-0.5 rounded text-[10px] font-semibold"
                        :class="ticket.status === 'APPROVED'
                          ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
                          : ticket.status === 'REJECTED'
                          ? 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30'
                          : 'bg-amber-500/20 text-amber-600 dark:text-amber-400 border border-amber-500/30 animate-pulse'"
                      >
                        {{ ticket.status === 'APPROVED' ? '✓ 已核准放行' : ticket.status === 'REJECTED' ? '✕ 已驳回' : '待人工审批' }}
                      </span>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 my-2.5 text-xs text-[var(--theme-text-body)]">
                      <div>
                        <span class="text-[var(--theme-text-muted)] text-[11px]">工单主题: </span>
                        <span class="font-semibold text-[var(--theme-text-title)]">{{ ticket.title }}</span>
                      </div>
                      <div>
                        <span class="text-[var(--theme-text-muted)] text-[11px]">目标设备: </span>
                        <span class="font-medium text-[var(--theme-text-title)]">{{ ticket.device_name || ('设备 #' + ticket.device_id) }}</span>
                      </div>
                      <div>
                        <span class="text-[var(--theme-text-muted)] text-[11px]">Trace ID: </span>
                        <code class="font-mono text-[11px] px-1 py-0.5 rounded bg-[var(--theme-border-subtle)]">{{ ticket.trace_id }}</code>
                      </div>
                      <div>
                        <span class="text-[var(--theme-text-muted)] text-[11px]">变更指令: </span>
                        <span class="font-bold text-[var(--theme-primary)]">{{ ticket.commands_count }} 条</span>
                      </div>
                    </div>

                    <div class="flex items-center justify-between pt-2 border-t border-amber-500/20 text-xs flex-wrap gap-2">
                      <span class="text-[11px] text-[var(--theme-text-muted)]">
                        <template v-if="ticket.status === 'APPROVED'">
                          工单已核准，Temporal 工作流正在调度执行配置下发。
                        </template>
                        <template v-else-if="ticket.status === 'REJECTED'">
                          工单已由操作员人工驳回，变更下发流程已终止。
                        </template>
                        <template v-else>
                          变更已挂起至 Temporal 工作流，待审批通过后下发。
                        </template>
                      </span>
                      <div class="flex items-center gap-2">
                        <button
                          v-if="ticket.status === 'AWAITING_APPROVAL' || !ticket.status"
                          @click="handleTicketDecision(ticket, 'reject')"
                          :disabled="actionLoadingTicket === ticket.trace_id"
                          class="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-rose-500/10 text-rose-500 border border-rose-500/20 hover:bg-rose-500 hover:text-white transition-all disabled:opacity-50 cursor-pointer"
                        >
                          驳回
                        </button>
                        <button
                          v-if="ticket.status === 'AWAITING_APPROVAL' || !ticket.status"
                          @click="handleTicketDecision(ticket, 'approve')"
                          :disabled="actionLoadingTicket === ticket.trace_id"
                          class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 text-white hover:bg-emerald-500 shadow-sm transition-all disabled:opacity-50 flex items-center gap-1 cursor-pointer"
                        >
                          <span v-if="actionLoadingTicket === ticket.trace_id" class="w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
                          <span>核准放行</span>
                        </button>
                        <button
                          @click="viewWorkflowMonitor(ticket.trace_id)"
                          class="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-[var(--theme-bg-card-secondary)] hover:bg-[var(--theme-border-subtle)] text-[var(--theme-text-title)] border border-[var(--theme-border-subtle)] flex items-center gap-1 transition-all cursor-pointer"
                          title="前往工作流监控查看完整执行链路与日志"
                        >
                          <span>查看工单与审批</span>
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="9 18 15 12 9 6"></polyline>
                          </svg>
                        </button>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- 叙述文本内容 -->
                <div v-if="msg.content" class="agent-narrative" v-html="formatMessageContent(msg.content)"></div>

                <!-- 代码预览块 (若有) -->
                <div v-if="msg.codeBlock" class="my-3 rounded-xl overflow-hidden border border-[var(--theme-border)] bg-[var(--theme-bg-terminal)] text-white text-xs font-mono">
                  <div class="flex items-center justify-between px-3.5 py-2 bg-black/40 border-b border-white/10 text-[11px] text-gray-400">
                    <span>{{ msg.codeBlock.title }}</span>
                    <div class="flex items-center gap-2.5">
                      <button
                        @click="copyText(msg.codeBlock.code, 'code_' + msg.id)"
                        class="hover:text-white transition-colors flex items-center gap-1 cursor-pointer text-[10px]"
                        :title="copiedId === 'code_' + msg.id ? t('cockpit.copied') : t('cockpit.copy')"
                      >
                        <svg v-if="copiedId !== 'code_' + msg.id" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                          <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                        </svg>
                        <svg v-else width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="text-emerald-400">
                          <polyline points="20 6 9 17 4 12"></polyline>
                        </svg>
                        <span :class="{ 'text-emerald-400 font-semibold': copiedId === 'code_' + msg.id }">
                          {{ copiedId === 'code_' + msg.id ? t('cockpit.copied') : t('cockpit.copy') }}
                        </span>
                      </button>
                      <span v-if="msg.codeBlock.sha" class="text-[10px]">{{ msg.codeBlock.sha }}</span>
                    </div>
                  </div>
                  <pre class="p-3.5 text-xs overflow-x-auto text-[var(--theme-text-code)] leading-relaxed select-text cursor-text">{{ msg.codeBlock.code }}</pre>
                </div>

                <!-- 生产安全阻断门禁卡片 (Gate Morphing) -->
                <div
                  v-if="msg.gate"
                  class="mt-3 p-4 rounded-xl border transition-all duration-300"
                  :class="getGateCardClass(msg.gate.status)"
                >
                  <!-- 挂起待审批状态 -->
                  <div v-if="msg.gate.status === 'pending'" class="flex flex-col gap-3">
                    <div class="flex items-center justify-between">
                      <div class="flex items-center gap-2">
                        <span class="w-2.5 h-2.5 rounded-full bg-rose-500 animate-ping"></span>
                        <span class="font-bold text-xs text-rose-500">{{ t('cockpit.gate.title') }}</span>
                      </div>
                      <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20">
                        {{ msg.gate.risk }}
                      </span>
                    </div>

                    <div class="text-xs text-[var(--theme-text-body)] leading-relaxed">
                      匹配规则：<code class="font-mono text-rose-500">{{ msg.gate.rule }}</code>
                      <div class="text-[11px] text-[var(--theme-text-muted)] mt-1">
                        核心路由与 BGP 宣告变更严禁自动化静默下发，必须由运维工程师确认后方可调度 Temporal 工作流。
                      </div>
                    </div>

                    <div class="flex items-center justify-end gap-2.5 pt-2 border-t border-[var(--theme-border-subtle)]">
                      <button
                        @click="chatStore.resolveGate(msg.gate.id, 'reject')"
                        class="btn-reject"
                      >
                        {{ t('cockpit.gate.reject') }}
                      </button>
                      <button
                        @click="chatStore.resolveGate(msg.gate.id, 'approve')"
                        class="btn-approve"
                      >
                        {{ t('cockpit.gate.approve') }}
                      </button>
                    </div>
                  </div>

                  <!-- 已核准通过状态 -->
                  <div v-else-if="msg.gate.status === 'approved'" class="animate-decision-pop flex items-start gap-3">
                    <div class="w-7 h-7 rounded-full bg-emerald-500 text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                      ✓
                    </div>
                    <div class="flex flex-col">
                      <span class="font-bold text-xs text-emerald-500">{{ t('cockpit.gate.approved') }}</span>
                      <span class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                        已向 Temporal 注入决策信号 <code>approval_decision -&gt; APPROVED</code>，工作流已恢复调度下发。
                      </span>
                    </div>
                  </div>

                  <!-- 已驳回阻断状态 -->
                  <div v-else class="animate-decision-pop flex items-start gap-3">
                    <div class="w-7 h-7 rounded-full bg-rose-500 text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
                      ✕
                    </div>
                    <div class="flex flex-col">
                      <span class="font-bold text-xs text-rose-500">{{ t('cockpit.gate.rejected') }}</span>
                      <span class="text-xs text-[var(--theme-text-muted)] mt-0.5">
                        该指令下发已就地终止，审计系统已记录 <code>REJECTED</code> 阻断动作，防范网络震荡。
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 打字思考波浪动效 -->
          <div v-if="chatStore.isTyping" class="chat-row">
            <div class="p-3.5 rounded-2xl bg-[var(--theme-bg-card)] border border-[var(--theme-border)] shadow-sm flex items-center gap-3">
              <div class="flex items-center gap-1.5">
                <span class="w-2 h-2 rounded-full bg-[var(--theme-primary)] animate-bounce" style="animation-delay: 0ms"></span>
                <span class="w-2 h-2 rounded-full bg-[var(--theme-accent)] animate-bounce" style="animation-delay: 150ms"></span>
                <span class="w-2 h-2 rounded-full bg-[var(--theme-danger)] animate-bounce" style="animation-delay: 300ms"></span>
              </div>
              <span class="text-xs text-[var(--theme-text-muted)] font-mono">{{ t('cockpit.typing') }}</span>
            </div>
          </div>
        </div>

        <!-- 底部指令交互舱 (Floating Dock) -->
        <div class="chat-dock">
          <div class="dock-context-bar justify-end">
            <div class="flex items-center gap-3">
              <button
                v-if="chatStore.isTyping"
                @click="chatStore.stopStreaming()"
                class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)] hover:bg-[var(--theme-danger)] hover:text-white transition-all flex items-center gap-1.5"
                :title="t('cockpit.stop')"
              >
                <span class="w-2 h-2 rounded-sm bg-current"></span>
                <span>{{ t('cockpit.stop') }}</span>
              </button>
              <div class="text-[11px] text-[var(--theme-text-muted)] hidden sm:block">
                {{ t('cockpit.enterHint') }}
              </div>
            </div>
          </div>

          <div class="dock-input-row">
            <input
              v-model="inputQuery"
              @keydown.enter="handleSend"
              type="text"
              id="dockInput"
              class="dock-input"
              :placeholder="t('cockpit.placeholder')"
            />
            <button
              @click="handleSend"
              :disabled="!inputQuery.trim() || chatStore.isTyping"
              class="dock-send-btn"
              title="下发指令"
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
                <line x1="22" y1="2" x2="11" y2="13"></line>
                <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>

        <!-- 3. 右侧多 Agent 协同流程抽屉 (对照流程图.dio 动态渐进展示，未触发的操作不予显示) -->
        <aside
          class="orchestration-drawer border-l border-[var(--theme-border)] bg-[var(--theme-bg-sidebar)] flex flex-col h-full flex-shrink-0 z-20 overflow-hidden"
          :class="chatStore.isOrchestrationDrawerOpen ? 'w-80 md:w-[360px]' : 'w-0 border-l-0'"
        >
          <div class="w-80 md:w-[360px] flex flex-col h-full flex-shrink-0">
            <!-- 抽屉头部 -->
            <div class="p-3 border-b border-[var(--theme-border)] flex items-center justify-between bg-[var(--theme-bg-card)]/70 backdrop-blur-sm">
            <div class="flex items-center gap-2">
              <span class="w-2 h-2 rounded-full" :class="chatStore.isTyping ? 'bg-[var(--theme-primary)] animate-ping' : 'bg-[var(--theme-primary)]'"></span>
              <div>
                <div class="text-xs font-bold text-[var(--theme-text-title)]">多 Agent 协同流程</div>
                <div class="text-[10px] text-[var(--theme-text-muted)]">实时调度链路</div>
              </div>
            </div>
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]">
                {{ currentFlowStageLabel }}
              </span>
              <button
                @click="chatStore.isOrchestrationDrawerOpen = false"
                class="p-1 rounded-lg text-[var(--theme-text-muted)] hover:text-[var(--theme-text-title)] hover:bg-[var(--theme-border-subtle)] transition-colors"
                title="收起面板"
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <line x1="18" y1="6" x2="6" y2="18"></line>
                  <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
              </button>
            </div>
          </div>

          <!-- 动态流程图节点容器 (严格遵循: 未触发的操作不予显示) -->
          <div class="flex-1 overflow-y-auto p-4 space-y-3 text-xs select-none">
            <!-- 节点 1: 用户操作 / 意图输入 (Entry) -->
            <div class="flow-node flow-node-user">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-md bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)] border border-[var(--theme-border)] flex items-center justify-center font-bold text-[10px]">1</span>
                  <span class="font-bold text-[var(--theme-text-title)]">用户意图输入</span>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold" :class="flowStages.stage1.status === 'completed' ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]' : 'bg-[var(--theme-border-subtle)] text-[var(--theme-text-muted)]'">
                  {{ flowStages.stage1.status === 'completed' ? '已发起' : '等待输入' }}
                </span>
              </div>
              <div v-if="flowStages.stage1.desc" class="text-[11px] text-[var(--theme-text-body)] truncate mt-1">
                {{ flowStages.stage1.desc }}
              </div>
              <div v-if="flowStages.stage1.timestamp" class="text-[10px] text-[var(--theme-text-muted)] mt-0.5 font-mono">
                {{ flowStages.stage1.timestamp }}
              </div>
            </div>

            <!-- 连接线 1 -> 2 (仅在触发阶段 2 时显示) -->
            <div v-if="flowStages.stage2.active" class="flow-connector animate-msg-enter">
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
              <div class="text-[11px] text-emerald-500 dark:text-emerald-400 text-center font-mono my-0.5 font-medium">派发运维意图</div>
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
            </div>

            <!-- 节点 2: 架构师 Agent (Planner) -->
            <div v-if="flowStages.stage2.active" class="flow-node flow-node-planner animate-msg-enter">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-md bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)] flex items-center justify-center font-bold text-[10px]">2</span>
                  <span class="font-bold text-[var(--theme-text-title)]">架构师 Agent</span>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold" :class="flowStages.stage2.status === 'completed' ? 'bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)]' : 'bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)] animate-pulse'">
                  {{ flowStages.stage2.status === 'completed' ? '方案已生成' : '规划中...' }}
                </span>
              </div>
              <div class="mt-1.5 pt-1.5 border-t border-[var(--theme-border-subtle)] flex items-center justify-between text-[10px]">
                <span class="text-[var(--theme-text-muted)]">设备核验</span>
                <span class="text-[var(--theme-primary)] font-mono font-medium">{{ flowStages.stage2.probeInfo }}</span>
              </div>
            </div>

            <!-- 连接线 2 -> 3 (仅在触发阶段 3 时显示) -->
            <div v-if="flowStages.stage3.active" class="flow-connector animate-msg-enter">
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
              <div class="text-[11px] text-emerald-500 dark:text-emerald-400 text-center font-mono my-0.5 font-medium">提交安全审计</div>
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
            </div>

            <!-- 节点 3: 代码与规则审计 (Auditor) -->
            <div v-if="flowStages.stage3.active" class="flow-node flow-node-auditor animate-msg-enter">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-md bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)] flex items-center justify-center font-bold text-[10px]">3</span>
                  <span class="font-bold text-[var(--theme-text-title)]">代码与规则审计</span>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold" :class="getAuditBadgeClass(flowStages.stage3.status)">
                  {{ getAuditBadgeText(flowStages.stage3.status) }}
                </span>
              </div>
              <div class="p-2 rounded-lg bg-[var(--theme-bg-card)] mt-1.5 border border-[var(--theme-border-subtle)] flex items-center justify-between text-[11px]">
                <span class="text-[var(--theme-text-muted)]">审查结果</span>
                <span class="font-mono text-[10px] font-semibold" :class="flowStages.stage3.status === 'blocked' ? 'text-[var(--theme-danger)]' : flowStages.stage3.status === 'awaiting_approval' ? 'text-amber-500' : 'text-[var(--theme-primary)]'">
                  {{ flowStages.stage3.desc }}
                </span>
              </div>
              <div v-if="flowStages.stage3.status === 'awaiting_approval'" class="mt-1 text-[10px] p-1.5 rounded bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 leading-tight">
                生产变更工单已创建，等待操作员人工核准。可在左侧对话卡片直接审批。
              </div>
              <div v-else-if="flowStages.stage3.status === 'blocked'" class="mt-1 text-[10px] p-1.5 rounded bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)] leading-tight">
                触发安全规则阻断，指令下发已被终止。
              </div>
            </div>

            <!-- 连接线 3 -> 4 (仅在触发阶段 4 时显示) -->
            <div v-if="flowStages.stage4.active" class="flow-connector animate-msg-enter">
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
              <div class="text-[11px] text-emerald-500 dark:text-emerald-400 text-center font-mono my-0.5 font-medium">协调计划派发</div>
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
            </div>

            <!-- 节点 4: 专科 Agent 协同任务派发 (Specialists) -->
            <div v-if="flowStages.stage4.active" class="flow-node flow-node-specialist animate-msg-enter">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-md bg-[var(--theme-primary-bg)] text-[var(--theme-primary)] border border-[var(--theme-primary-border)] flex items-center justify-center font-bold text-[10px]">4</span>
                  <span class="font-bold text-[var(--theme-text-title)]">专科 Agent 执行</span>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold" :class="flowStages.stage4.status === 'completed' ? 'bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]' : 'bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)] animate-pulse'">
                  {{ flowStages.stage4.status === 'completed' ? '下发完成' : '执行中...' }}
                </span>
              </div>
              <div class="grid grid-cols-2 gap-2 mt-2 text-[10px]">
                <div class="p-2 rounded-lg bg-[var(--theme-bg-card)] border border-[var(--theme-border-subtle)]">
                  <div class="font-semibold text-[var(--theme-text-title)]">网络设备 Agent</div>
                  <div class="text-[var(--theme-text-muted)] text-[9px] mt-0.5">SSH/NETCONF 直连</div>
                </div>
                <div class="p-2 rounded-lg bg-[var(--theme-bg-card)] border border-[var(--theme-border-subtle)]">
                  <div class="font-semibold text-[var(--theme-text-title)]">服务器主机 Agent</div>
                  <div class="text-[var(--theme-text-muted)] text-[9px] mt-0.5">Host/容器环境</div>
                </div>
              </div>
            </div>

            <!-- 连接线 4 -> 5 (仅在触发阶段 5 时显示) -->
            <div v-if="flowStages.stage5.active" class="flow-connector animate-msg-enter">
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
              <div class="text-[11px] text-emerald-500 dark:text-emerald-400 text-center font-mono my-0.5 font-medium">移交闭环复测</div>
              <div class="w-0.5 h-3 bg-emerald-500/50 mx-auto"></div>
            </div>

            <!-- 节点 5: 验收与故障排查 Agent (Inspector) -->
            <div v-if="flowStages.stage5.active" class="flow-node flow-node-inspector animate-msg-enter">
              <div class="flex items-center justify-between mb-1">
                <div class="flex items-center gap-2">
                  <span class="w-5 h-5 rounded-md bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)] flex items-center justify-center font-bold text-[10px]">5</span>
                  <span class="font-bold text-[var(--theme-text-title)]">验收与复核 Agent</span>
                </div>
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]">
                  ✓ 验收通过
                </span>
              </div>
              <div class="mt-2 p-2 rounded-lg bg-[var(--theme-bg-card)] border border-[var(--theme-border-subtle)] text-[10px] flex items-center justify-between">
                <span class="text-[var(--theme-text-muted)]">闭环状态</span>
                <span class="font-semibold text-[var(--status-online)]">流程验证完成并归档</span>
              </div>
            </div>

            <!-- 未触发下一阶段时的轻量指引提示 (严格满足: 未触发的操作不显示) -->
            <div v-if="!flowStages.stage5.active" class="py-3 text-center text-[10px] text-[var(--theme-text-muted)] flex items-center justify-center gap-1.5">
              <span class="w-1.5 h-1.5 rounded-full bg-[var(--theme-text-muted)] opacity-50"></span>
              <span>等待协同步骤触发...</span>
            </div>
          </div>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted, watch, inject } from "vue";
import { useChatStore, type ToolStep } from "../stores/chatStore";
import { useDeviceStore } from "../stores/deviceStore";
import { useWorkflowStore } from "../stores/workflowStore";
import { useSettingsStore } from "../stores/settingsStore";
import { useI18n } from "../i18n";
import { renderMarkdown } from "../utils/markdown";
import type { ChatSessionSummary } from "../api/client";

const chatStore = useChatStore();
const deviceStore = useDeviceStore();
const workflowStore = useWorkflowStore();
const settingsStore = useSettingsStore();
const { t } = useI18n();
const inputQuery = ref("");
const streamRef = ref<HTMLElement | null>(null);

const isDrawerOpen = ref(true);
const editingSessionId = ref<string | null>(null);
const editingTitle = ref("");

const copiedId = ref<string | null>(null);
let copyTimeout: number | undefined;

async function copyText(text: string, id?: string) {
  if (!text) return;
  try {
    if (navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.left = "-9999px";
      textarea.style.top = "-9999px";
      document.body.appendChild(textarea);
      textarea.focus();
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
    }
    if (id) {
      copiedId.value = id;
      if (copyTimeout) clearTimeout(copyTimeout);
      copyTimeout = window.setTimeout(() => {
        copiedId.value = null;
      }, 2000);
    }
  } catch (err) {
    console.error("Failed to copy text:", err);
  }
}

function handleStreamClick(event: MouseEvent) {
  const target = (event.target as HTMLElement).closest(".code-copy-btn");
  if (!target) return;
  const container = target.closest(".markdown-code-block");
  if (!container) return;
  const pre = container.querySelector("pre");
  if (!pre) return;
  const code = pre.textContent || "";
  copyText(code);
  const statusSpan = target.querySelector(".copy-status-text");
  if (statusSpan) {
    const original = statusSpan.textContent;
    statusSpan.textContent = t("cockpit.copied");
    target.classList.add("text-emerald-400");
    setTimeout(() => {
      statusSpan.textContent = original;
      target.classList.remove("text-emerald-400");
    }, 2000);
  }
}

function toggleDrawer() {
  isDrawerOpen.value = !isDrawerOpen.value;
}

const currentSessionTitle = computed(() => {
  if (!chatStore.activeSessionId) return t("cockpit.readyTitle");
  const current = chatStore.sessions.find((s) => s.id === chatStore.activeSessionId);
  return current ? current.title : t("cockpit.readyTitle");
});

// 流程图节点动态激活计算 (严格对照 /docs/diagrams/流程图.dio)
// 核心规则: 如果没有触发到下一个操作，则不显示 (未触发节点与连接线不予渲染)
const flowStages = computed(() => {
  const lastUserMsg = chatStore.messages.filter((m) => m.role === "user").slice(-1)[0];
  const lastAgentMsg = chatStore.messages.filter((m) => m.role === "agent").slice(-1)[0];

  const hasUserIntent = Boolean(lastUserMsg);
  const isTyping = chatStore.isTyping;
  const hasAgentContent = Boolean(lastAgentMsg && lastAgentMsg.content);
  const toolSteps = lastAgentMsg?.toolSteps || [];
  const subagentLogs = lastAgentMsg?.subagentLogs || [];
  const tickets = lastAgentMsg?.tickets || [];
  const gate = lastAgentMsg?.gate;

  // 阶段 1: 用户 / Agent 操作界面
  const stage1Active = true;
  const stage1Data = {
    desc: lastUserMsg
      ? `已下发意图: "${lastUserMsg.content.slice(0, 40)}${lastUserMsg.content.length > 40 ? '...' : ''}"`
      : "等待在交互舱输入自然语言运维意图或排障指令",
    status: hasUserIntent ? "completed" : "waiting",
    timestamp: lastUserMsg?.timestamp || "",
  };

  // 阶段 2: 架构师 Agent (Planner)
  // 触发条件: 用户发起意图后，进入 Agent 思考规划或已有回复
  const stage2Active = hasUserIntent && (isTyping || hasAgentContent || toolSteps.length > 0);
  const probeStep = toolSteps.find((s) =>
    s.name.includes("probe") ||
    s.name.includes("baseline") ||
    s.name.includes("status") ||
    s.name.includes("query") ||
    s.name.includes("device")
  );
  const stage2Completed = toolSteps.length > 0 || (!isTyping && hasAgentContent);
  const stage2Data = {
    status: stage2Completed ? "completed" : "running",
    probeInfo: probeStep ? `探针完成 (${probeStep.name})` : (stage2Active ? "监控事实: 设备在线正常" : "待探测"),
  };

  // 阶段 3: 纯代码与审计师 Agent 门禁 (Auditor)
  // 触发条件: 出现门禁判定 (gate)、工单 (tickets)、工具调用执行 (toolSteps) 或规划方案形成后
  const hasGate = Boolean(gate);
  const hasTickets = tickets.length > 0;
  const hasTools = toolSteps.length > 0;
  const stage3Active = stage2Active && (hasGate || hasTickets || hasTools || (!isTyping && hasAgentContent));

  let auditStatus: "running" | "completed" | "blocked" | "approved" | "awaiting_approval" = "running";
  let auditVerdict = "规则审查中";
  if (gate) {
    if (gate.status === "approved") {
      auditStatus = "approved";
      auditVerdict = `规则放行 (${gate.rule})`;
    } else if (gate.status === "rejected") {
      auditStatus = "blocked";
      auditVerdict = `拦截阻断 (${gate.rule})`;
    } else {
      auditStatus = "awaiting_approval";
      auditVerdict = `挂起待审批 (${gate.rule})`;
    }
  } else if (hasTickets) {
    const isApproved = tickets.every((t: any) => t.status === "APPROVED");
    const isRejected = tickets.some((t: any) => t.status === "REJECTED");
    if (isApproved) {
      auditStatus = "approved";
      auditVerdict = `工单已核准 (${tickets[0].title})`;
    } else if (isRejected) {
      auditStatus = "blocked";
      auditVerdict = `工单已驳回 (${tickets[0].title})`;
    } else {
      auditStatus = "awaiting_approval";
      auditVerdict = `转变更工单 (${tickets[0].title})`;
    }
  } else if (hasTools || (!isTyping && hasAgentContent)) {
    auditStatus = "completed";
    auditVerdict = "安全规则审查通过，合规放行";
  }

  const stage3Data = {
    desc: auditVerdict,
    status: auditStatus,
  };

  // 阶段 4: 专科 Agent 协同派发与连接授权 (Specialists)
  // 触发条件: 委派任务 (delegate_subagent_task) 或专科日志 (subagentLogs) 或安全放行后的具体指令下发
  const isDelegated = toolSteps.some((s) => s.name === "delegate_subagent_task");
  const hasCommandExec = toolSteps.some((s) => s.name === "execute_diagnostic_cmd" || s.name === "execute_device_command");
  const stage4Active = stage3Active && (isDelegated || subagentLogs.length > 0 || hasCommandExec || (hasTools && (auditStatus === "completed" || auditStatus === "approved")));

  const stage4Data = {
    status: !isTyping ? "completed" : "running",
  };

  // 阶段 5: 验收与故障排查 Agent (Inspector)
  // 触发条件: 专科执行已收敛完成，且整体交互完成或输出最终报告
  const stage5Active = stage4Active && (!isTyping && hasAgentContent);
  const stage5Data = {
    status: "completed",
  };

  return {
    stage1: { active: stage1Active, ...stage1Data },
    stage2: { active: stage2Active, ...stage2Data },
    stage3: { active: stage3Active, ...stage3Data },
    stage4: { active: stage4Active, ...stage4Data },
    stage5: { active: stage5Active, ...stage5Data },
  };
});

const currentFlowStageLabel = computed(() => {
  if (flowStages.value.stage5.active) return "5/5 闭环验收";
  if (flowStages.value.stage4.active) return "4/5 专科协同";
  if (flowStages.value.stage3.active) return "3/5 安全审计";
  if (flowStages.value.stage2.active) return "2/5 架构规划";
  if (flowStages.value.stage1.status === "completed") return "1/5 意图发起";
  return "待就绪";
});

function getAuditBadgeClass(status: string) {
  if (status === "approved" || status === "completed") {
    return "bg-[var(--status-online-bg)] text-[var(--status-online)] border border-[var(--status-online-border)]";
  }
  if (status === "blocked") {
    return "bg-[var(--theme-danger-bg)] text-[var(--theme-danger)] border border-[var(--theme-danger-border)]";
  }
  if (status === "awaiting_approval") {
    return "bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30 animate-pulse";
  }
  return "bg-[var(--theme-accent-bg)] text-[var(--theme-accent)] border border-[var(--theme-accent-border)] animate-pulse";
}

function getAuditBadgeText(status: string) {
  if (status === "approved") return "✓ 审批放行";
  if (status === "completed") return "✓ 规则合规放行";
  if (status === "blocked") return "⚠️ 规则拦截阻断";
  if (status === "awaiting_approval") return "📋 待人工核准";
  return "审计审查中...";
}

interface GroupedSessions {
  today: ChatSessionSummary[];
  yesterday: ChatSessionSummary[];
  earlier: ChatSessionSummary[];
}

const groupedSessions = computed<GroupedSessions>(() => {
  const now = new Date();
  const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const yesterdayStart = todayStart - 24 * 60 * 60 * 1000;

  const groups: GroupedSessions = {
    today: [],
    yesterday: [],
    earlier: [],
  };

  for (const s of chatStore.sessions) {
    const updatedTime = new Date(s.updated_at || s.created_at).getTime();
    if (updatedTime >= todayStart) {
      groups.today.push(s);
    } else if (updatedTime >= yesterdayStart) {
      groups.yesterday.push(s);
    } else {
      groups.earlier.push(s);
    }
  }

  return groups;
});

onMounted(async () => {
  if (deviceStore.devices.length === 0) {
    await deviceStore.fetchDevices();
  }
  if (workflowStore.runs.length === 0) {
    await workflowStore.fetchRuns();
  }
  // 获取历史会话列表
  await chatStore.fetchSessions();
  // 若存在最近会话且未选择，自动载入最新一个
  if (chatStore.sessions.length > 0 && !chatStore.activeSessionId) {
    await chatStore.selectSession(chatStore.sessions[0].id);
  }
});

function handleNewChat() {
  chatStore.createNewSession();
}

function startRename(s: ChatSessionSummary) {
  editingSessionId.value = s.id;
  editingTitle.value = s.title;
}

async function saveRename(sessionId: string) {
  if (editingTitle.value.trim()) {
    await chatStore.renameSession(sessionId, editingTitle.value.trim());
  }
  editingSessionId.value = null;
}

function cancelRename() {
  editingSessionId.value = null;
}

async function confirmDelete(sessionId: string) {
  if (window.confirm(t("cockpit.session.deleteConfirm"))) {
    await chatStore.deleteSession(sessionId);
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (streamRef.value) {
      streamRef.value.scrollTop = streamRef.value.scrollHeight;
    }
  });
}

watch(
  () => {
    const last = chatStore.messages[chatStore.messages.length - 1];
    return last ? last.content.length : 0;
  },
  () => {
    scrollToBottom();
  }
);

function handleSend() {
  const q = inputQuery.value.trim();
  if (!q) return;
  chatStore.sendMessage(q);
  inputQuery.value = "";
  scrollToBottom();
}

function formatMessageContent(raw: string): string {
  if (!raw) return "";
  return renderMarkdown(raw);
}

function getGateCardClass(status: string) {
  if (status === "approved") {
    return "bg-emerald-500/10 border-emerald-500/20";
  }
  if (status === "rejected") {
    return "bg-rose-500/10 border-rose-500/20";
  }
  return "bg-amber-500/10 border-amber-500/30";
}

const navigateToView = inject<(view: string) => void>("navigateToView");
const expandedStepKeys = ref<Record<string, boolean>>({});

function getStepKey(step: ToolStep): string {
  return step.tool_call_id || `${step.name}_${JSON.stringify(step.arguments || {})}`;
}

function toggleToolStep(step: ToolStep) {
  const key = getStepKey(step);
  expandedStepKeys.value[key] = !isStepExpanded(step);
}

function isStepExpanded(step: ToolStep): boolean {
  const key = getStepKey(step);
  if (expandedStepKeys.value[key] !== undefined) {
    return expandedStepKeys.value[key];
  }
  return step.status === "running" || step.status === "error";
}

function getToolDisplayName(name: string): string {
  const map: Record<string, string> = {
    query_devices: "拓扑资产查询",
    execute_diagnostic_cmd: "设备只读诊断",
    collect_device_snapshot: "配置快照采集",
    create_change_ticket: "创建变更工单",
    delegate_subagent_task: "专家 Agent 协作",
  };
  return map[name] || name;
}

const actionLoadingTicket = ref<string | null>(null);

async function handleTicketDecision(ticket: any, action: "approve" | "reject") {
  actionLoadingTicket.value = ticket.trace_id;
  try {
    await chatStore.resolveTicket(ticket.trace_id, action);
  } catch (err: any) {
    alert((action === "approve" ? "核准" : "驳回") + "工单失败: " + (err.message || err));
  } finally {
    actionLoadingTicket.value = null;
  }
}

async function viewWorkflowMonitor(traceId: string) {
  try {
    await workflowStore.fetchRuns();
    const matched = workflowStore.runs.find((r) => r.trace_id === traceId || r.id === traceId);
    if (matched) {
      workflowStore.activeRunId = matched.id;
    }
    workflowStore.activeSubTab = "manual";
  } catch (err) {
    console.error("Failed to sync runs before navigating:", err);
  }
  navigateToView?.("view-monitor");
}
</script>
