import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./App.vue";
import "./assets/styles/main.css";
import { useThemeStore } from "./stores/themeStore";
import { useModeStore } from "./stores/modeStore";

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);

// 初始化皮肤主题与运行模式
const themeStore = useThemeStore();
themeStore.initTheme();

const modeStore = useModeStore();
modeStore.initMode();

app.mount("#app");
