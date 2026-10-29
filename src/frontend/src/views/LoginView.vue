<template>
  <div class="login-view fixed inset-0 z-50 flex items-center justify-center bg-white text-zinc-900 font-sans overflow-hidden select-none">
    <!-- 居中认证容器 -->
    <div class="relative z-10 w-full max-w-md px-6 py-8 mx-4">
      <div class="relative rounded-2xl border border-red-100 bg-white p-8 shadow-[0_20px_50px_rgba(239,68,68,0.18)]">
        <!-- 1. Logo 徽标与完整项目名称 (无 logo 框，原版 SVG 居中) -->
        <div class="flex flex-col items-center justify-center mb-6">
          <img
            :src="harukazeLogo"
            alt="HarukazeCockpit Logo"
            class="w-80 max-w-full h-auto object-contain"
          />
        </div>

        <!-- 2. 登录表单 -->
        <form @submit.prevent="handleLogin" class="space-y-4 pt-2">
          <!-- 用户名 -->
          <div>
            <label class="block text-xs font-semibold text-zinc-700 mb-1.5">账号</label>
            <div class="relative">
              <input
                v-model="username"
                type="text"
                required
                autocomplete="username"
                placeholder="请输入登录用户名"
                class="login-input w-full px-3.5 py-2.5 bg-zinc-50 border border-zinc-300 rounded-xl text-sm text-zinc-900 placeholder-zinc-400 focus:outline-none focus:bg-white focus:border-red-600 focus:ring-2 focus:ring-red-600/10 transition-all font-medium"
                :disabled="isLoading"
              />
            </div>
          </div>

          <!-- 密码 -->
          <div>
            <label class="block text-xs font-semibold text-zinc-700 mb-1.5">密码</label>
            <div class="relative">
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                required
                autocomplete="current-password"
                placeholder="请输入密码"
                class="login-input w-full px-3.5 py-2.5 pr-10 bg-zinc-50 border border-zinc-300 rounded-xl text-sm text-zinc-900 placeholder-zinc-400 focus:outline-none focus:bg-white focus:border-red-600 focus:ring-2 focus:ring-red-600/10 transition-all font-medium"
                :disabled="isLoading"
              />
              <button
                type="button"
                @click="showPassword = !showPassword"
                class="login-eye-btn absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-600 transition-colors focus:outline-none cursor-pointer"
                tabindex="-1"
              >
                <!-- 眼睛图标 -->
                <svg v-if="!showPassword" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
                <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                </svg>
              </button>
            </div>
          </div>

          <!-- 错误提示 -->
          <div v-if="errorMessage" class="p-2.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-600 flex items-center gap-2">
            <svg class="w-4 h-4 shrink-0 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>{{ errorMessage }}</span>
          </div>

          <!-- 提交登录按钮 -->
          <button
            type="submit"
            :disabled="isLoading"
            class="login-submit-btn w-full mt-2 py-2.5 px-4 bg-red-600 hover:bg-red-700 active:bg-red-800 text-white font-semibold text-sm rounded-xl shadow-sm transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 cursor-pointer"
          >
            <svg v-if="isLoading" class="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
            </svg>
            <span>{{ isLoading ? "正在验证..." : "登 录" }}</span>
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { api } from "../api/client";
import { useAuthStore } from "../stores/authStore";
import harukazeLogo from "../../logo/HarukazeCockpit.svg";

const emit = defineEmits<{
  (e: "login-success"): void;
}>();

const authStore = useAuthStore();

const username = ref("");
const password = ref("");
const showPassword = ref(false);
const isLoading = ref(false);
const errorMessage = ref("");

async function handleLogin() {
  if (!username.value.trim() || !password.value) return;

  isLoading.value = true;
  errorMessage.value = "";

  try {
    const res = await api.login({
      username: username.value.trim(),
      password: password.value,
    });

    authStore.setAuth(res.access_token, {
      id: res.user_id,
      username: res.username,
      role: res.role,
      is_active: true,
      allow_password_change: res.allow_password_change ?? true,
    });

    emit("login-success");
  } catch (err: any) {
    errorMessage.value = err.message || "登录失败，请检查账号密码";
  } finally {
    isLoading.value = false;
  }
}
</script>

<style scoped>
/* 确保登录界面提交按钮、输入框与眼睛图标完全不受全局主题（尤其是玻璃拟态的透明/白色文字覆盖）污染 */
.login-submit-btn {
  background-color: #dc2626 !important;
  color: #ffffff !important;
  border: none !important;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05) !important;
}
.login-submit-btn:hover:not(:disabled) {
  background-color: #b91c1c !important;
  color: #ffffff !important;
}
.login-submit-btn:active:not(:disabled) {
  background-color: #991b1b !important;
}
.login-submit-btn:disabled {
  opacity: 0.5 !important;
  cursor: not-allowed !important;
}

.login-input {
  color: #18181b !important;
  background-color: #f4f4f5 !important;
  border-color: #d4d4d8 !important;
}
.login-input:focus {
  background-color: #ffffff !important;
  border-color: #dc2626 !important;
  box-shadow: 0 0 0 2px rgba(220, 38, 38, 0.1) !important;
}

.login-eye-btn {
  background-color: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: #a1a1aa !important;
}
.login-eye-btn:hover {
  background-color: transparent !important;
  border: none !important;
  color: #52525b !important;
}
</style>
