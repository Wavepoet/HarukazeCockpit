import { useModeStore } from "../stores/modeStore";

export interface SseProgressEvent {
  step: string;
  status: "pending" | "running" | "completed" | "failed" | "suspended";
  detail: string;
  timestamp: string;
}

export type ProgressCallback = (event: SseProgressEvent) => void;
export type FinishCallback = (status: string) => void;

export class WorkflowEventStream {
  private eventSource: EventSource | null = null;
  private mockTimer: number | null = null;

  constructor(
    private traceId: string,
    private onProgress: ProgressCallback,
    private onFinish: FinishCallback
  ) {}

  start() {
    const modeStore = useModeStore();
    if (modeStore.isMockMode) {
      this.startMockStream();
    } else {
      this.startLiveStream();
    }
  }

  stop() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    if (this.mockTimer) {
      clearInterval(this.mockTimer);
      this.mockTimer = null;
    }
  }

  private startLiveStream() {
    this.eventSource = new EventSource(`/api/v1/runs/${this.traceId}/events`);

    this.eventSource.addEventListener("progress", (e) => {
      try {
        const data: SseProgressEvent = JSON.parse(e.data);
        this.onProgress(data);
      } catch (err) {
        console.error("Failed to parse SSE progress data:", err);
      }
    });

    this.eventSource.addEventListener("finish", (e) => {
      try {
        const data = JSON.parse(e.data);
        this.onFinish(data.status || "COMPLETED");
      } catch {
        this.onFinish("COMPLETED");
      }
      this.stop();
    });

    this.eventSource.onerror = () => {
      // 网络波动由 EventSource 自动重试
    };
  }

  private startMockStream() {
    const mockSteps: SseProgressEvent[] = [
      { step: "快照比对", status: "completed", detail: "SHA-256 核验一致", timestamp: new Date().toLocaleTimeString() },
      { step: "规则检测", status: "completed", detail: "未命中硬阻断策略", timestamp: new Date().toLocaleTimeString() },
      { step: "人工审批", status: "completed", detail: "操作员已签批放行", timestamp: new Date().toLocaleTimeString() },
      { step: "设备下发", status: "running", detail: "Pty 管道配置写入中...", timestamp: new Date().toLocaleTimeString() },
      { step: "设备下发", status: "completed", detail: "下发成功 (耗时 420ms)", timestamp: new Date().toLocaleTimeString() },
      { step: "后置核验", status: "completed", detail: "防漂移二次核验通过", timestamp: new Date().toLocaleTimeString() },
    ];

    let index = 0;
    this.mockTimer = window.setInterval(() => {
      if (index < mockSteps.length) {
        this.onProgress(mockSteps[index]);
        index++;
      } else {
        this.onFinish("COMPLETED");
        this.stop();
      }
    }, 1200);
  }
}
