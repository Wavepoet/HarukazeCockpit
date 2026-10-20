export type TerminalDataCallback = (data: string) => void;

export class TerminalWsClient {
  private ws: WebSocket | null = null;
  private pingTimer: number | null = null;

  constructor(
    private deviceId: string,
    private onData: TerminalDataCallback,
    private onStatusChange?: (status: "connected" | "disconnected" | "connecting") => void
  ) {}

  connect(cols = 80, rows = 24) {
    this.connectLive(cols, rows);
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    if (this.pingTimer) {
      clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
    this.onStatusChange?.("disconnected");
  }

  send(data: string) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(data);
    }
  }

  sendResize(cols: number, rows: number) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: "resize", cols, rows }));
    }
  }

  private connectLive(cols: number, rows: number) {
    this.onStatusChange?.("connecting");
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const token = localStorage.getItem("hz_auth_token") || "";
    const tokenQuery = token ? `?token=${encodeURIComponent(token)}` : "";
    const url = `${protocol}//${window.location.host}/ws/v1/devices/${this.deviceId}/terminal${tokenQuery}`;

    try {
      this.ws = new WebSocket(url);
    } catch (err) {
      console.error("Failed to instantiate WebSocket:", err);
      this.onStatusChange?.("disconnected");
      return;
    }

    this.ws.onopen = () => {
      this.onStatusChange?.("connected");
      // 同步初始视口尺寸
      this.sendResize(cols, rows);
      // 启动心跳
      this.pingTimer = window.setInterval(() => {
        if (this.ws?.readyState === WebSocket.OPEN) {
          this.ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 30000);
    };

    this.ws.onmessage = (event) => {
      if (typeof event.data === "string") {
        try {
          const json = JSON.parse(event.data);
          if (json.type === "pong") return; // 心跳应答忽略
          if (json.error) {
            const errorBanner = `\r\n\x1b[1;31m[hzrukaze Cockpit] TERMINAL ERROR: ${json.error}\x1b[0m\r\n`;
            this.onData(errorBanner);
            return;
          }
        } catch {
          // 常规 ANSI 文本流
        }
        this.onData(event.data);
      }
    };

    this.ws.onclose = () => {
      this.disconnect();
    };

    this.ws.onerror = () => {
      this.disconnect();
    };
  }
}
