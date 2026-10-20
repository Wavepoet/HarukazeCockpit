import { defineStore } from "pinia";
import { ref, computed } from "vue";

export interface UserProfile {
  id: number;
  username: string;
  role: "admin" | "operator" | string;
  is_active: boolean;
  allow_password_change?: boolean;
  created_at?: string;
  updated_at?: string;
}

export const useAuthStore = defineStore("auth", () => {
  const token = ref<string | null>(localStorage.getItem("hz_auth_token"));
  function loadCachedUser(): UserProfile | null {
    const cached = localStorage.getItem("hz_auth_user");
    if (cached) {
      try {
        return JSON.parse(cached);
      } catch {
        return null;
      }
    }
    return null;
  }

  const user = ref<UserProfile | null>(loadCachedUser());

  const isAuthenticated = computed(() => !!token.value);
  const isAdmin = computed(() => user.value?.role === "admin");

  function setAuth(newToken: string, userProfile: UserProfile) {
    token.value = newToken;
    user.value = userProfile;
    localStorage.setItem("hz_auth_token", newToken);
    localStorage.setItem("hz_auth_user", JSON.stringify(userProfile));
  }

  function clearAuth() {
    token.value = null;
    user.value = null;
    localStorage.removeItem("hz_auth_token");
    localStorage.removeItem("hz_auth_user");
  }

  return {
    token,
    user,
    isAuthenticated,
    isAdmin,
    setAuth,
    clearAuth,
  };
});
