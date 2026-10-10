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

  constructor(
    private traceId: string,
    private onProgress: ProgressCallback,
    private onFinish: FinishCallback
  ) {}

  start() {
    this.startLiveStream();
  }

  stop() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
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
}
