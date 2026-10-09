import { useModeStore } from "../stores/modeStore";

export type TerminalDataCallback = (data: string) => void;

export class TerminalWsClient {
  private ws: WebSocket | null = null;
  private pingTimer: number | null = null;
  private mockInputBuffer = "";

  constructor(
    private deviceId: string,
    private onData: TerminalDataCallback,
    private onStatusChange?: (status: "connected" | "disconnected" | "connecting") => void
  ) {}

  connect(cols = 80, rows = 24) {
    const modeStore = useModeStore();
    if (modeStore.isMockMode) {
      this.connectMock();
    } else {
      this.connectLive(cols, rows);
    }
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
    const modeStore = useModeStore();
    if (modeStore.isMockMode) {
      this.handleMockInput(data);
    } else if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(data);
    }
  }

  sendResize(cols: number, rows: number) {
    const modeStore = useModeStore();
    if (!modeStore.isMockMode && this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: "resize", cols, rows }));
    }
  }

  // --- Live WebSocket Implementation ---
  private connectLive(cols: number, rows: number) {
    this.onStatusChange?.("connecting");
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${protocol}//${window.location.host}/ws/v1/devices/${this.deviceId}/terminal`;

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

  // --- Mock Echo & Defusal Implementation ---
  private connectMock() {
    this.onStatusChange?.("connected");
    this.mockInputBuffer = "";

    // 输出连接成功欢迎标识
    setTimeout(() => {
      this.onData("\x1b[2J\x1b[H"); // 清屏
      this.onData("\x1b[1;36m============================================================\x1b[0m\r\n");
      this.onData(`\x1b[1;32m Connected to device: ${this.deviceId} via Web-PTY Gateway\x1b[0m\r\n`);
      this.onData("\x1b[1;33m [MODE: MOCK SIMULATOR] ANSI LineBuffer & Live Defusal Active\x1b[0m\r\n");
      this.onData("\x1b[1;36m============================================================\x1b[0m\r\n\r\n");
      this.onData("\x1b[1;32madmin@sw-core-01#\x1b[0m ");
    }, 100);
  }

  private handleMockInput(data: string) {
    for (let i = 0; i < data.length; i++) {
      const char = data[i];

      // 回车触发
      if (char === "\r" || char === "\n") {
        this.processMockCommand(this.mockInputBuffer);
        this.mockInputBuffer = "";
      }
      // 退格处理 (0x7f or 0x08)
      else if (char === "\x7f" || char === "\x08") {
        if (this.mockInputBuffer.length > 0) {
          this.mockInputBuffer = this.mockInputBuffer.slice(0, -1);
          this.onData("\b \b");
        }
      }
      // Ctrl+C (0x03)
      else if (char === "\x03") {
        this.mockInputBuffer = "";
        this.onData("^C\r\n\x1b[1;32madmin@sw-core-01#\x1b[0m ");
      }
      // 常规字符回显
      else {
        this.mockInputBuffer += char;
        this.onData(char);
      }
    }
  }

  private processMockCommand(rawCmd: string) {
    const cmd = rawCmd.trim();
    this.onData("\r\n");

    if (!cmd) {
      this.onData("\x1b[1;32madmin@sw-core-01#\x1b[0m ");
      return;
    }

    // 1. 模拟回车高危拆弹 (CRITICAL DEFUSAL)
    if (/rm\s+(-rf|-r)\s+[/~]/i.test(cmd) || /write\s+erase/i.test(cmd)) {
      this.onData(
        `\x1b[1;31m[hzrukaze Cockpit] CRITICAL DEFUSAL: Command '${cmd}' blocked by security rule!\x1b[0m\r\n`
      );
      this.onData(
        `\x1b[1;33m[hzrukaze Cockpit] Injected SIGINT (\\x03) to cancel remote execution.\x1b[0m\r\n`
      );
      this.onData(`\x1b[1;31m^C\x1b[0m\r\n\x1b[1;32madmin@sw-core-01#\x1b[0m `);
      return;
    }

    // 2. 模拟巡检指令回显
    if (cmd.startsWith("show") || cmd.startsWith("display") || cmd === "ls" || cmd === "ip addr") {
      setTimeout(() => {
        if (cmd.includes("bgp")) {
          this.onData(
            `BGP router identifier 192.168.10.1, local AS number 65001\r\n` +
            `Neighbor        V    AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd\r\n` +
            `192.168.10.2    4 65001   12845   12846        0    0    0 03:14:22        14\r\n` +
            `192.168.10.5    4 65002    8492    8490        0    0    0 01:42:10         2\r\n`
          );
        } else if (cmd.includes("version") || cmd.includes("ip")) {
          this.onData(
            `Cisco IOS XE Software, Version 17.09.04a\r\n` +
            `ROM: IOS-XE ROMMON\r\n` +
            `SW-CORE-01 uptime is 42 weeks, 3 days, 14 hours, 28 minutes\r\n` +
            `cisco Catalyst 9500 (Quad-Core) processor with 16777216K bytes of memory.\r\n`
          );
        } else {
          this.onData(
            `GigabitEthernet0/0/1 is up, line protocol is up (connected)\r\n` +
            `  Hardware is Gigabit Ethernet, address is 0050.56a1.2b3c\r\n` +
            `  Internet address is 192.168.10.1/24\r\n` +
            `  MTU 1500 bytes, BW 1000000 Kbit/sec, DLY 10 usec\r\n`
          );
        }
        this.onData(`\r\n\x1b[1;32madmin@sw-core-01#\x1b[0m `);
      }, 80);
      return;
    }

    // 3. 常规指令模拟
    setTimeout(() => {
      this.onData(`[Pty dispatch completed with exit_code: 0, duration: 8.4ms]\r\n`);
      this.onData(`\x1b[1;32madmin@sw-core-01#\x1b[0m `);
    }, 60);
  }
}
