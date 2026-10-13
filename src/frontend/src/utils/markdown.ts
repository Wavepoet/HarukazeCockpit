import { Marked } from "marked";
import DOMPurify from "dompurify";

const marked = new Marked({
  gfm: true,
  breaks: true,
});

marked.use({
  renderer: {
    table(token) {
      let headerCells = "";
      for (let r = 0; r < token.header.length; r++) {
        headerCells += this.tablecell(token.header[r]);
      }
      const thead = this.tablerow({ text: headerCells });

      let bodyRows = "";
      for (let r = 0; r < token.rows.length; r++) {
        const row = token.rows[r];
        let rowCells = "";
        for (let i = 0; i < row.length; i++) {
          rowCells += this.tablecell(row[i]);
        }
        bodyRows += this.tablerow({ text: rowCells });
      }
      const tbody = bodyRows ? `<tbody>${bodyRows}</tbody>` : "";

      return `<div class="markdown-table-wrapper"><table class="markdown-table"><thead>${thead}</thead>${tbody}</table></div>`;
    },
    code({ text, lang }) {
      const language = (lang || "CODE").toUpperCase();
      const codeContent = text ? text.trim() : "";
      return `<div class="markdown-code-block my-2.5 rounded-xl overflow-hidden border border-[var(--theme-border)] bg-[var(--theme-bg-terminal)] text-white text-xs font-mono"><div class="flex items-center justify-between px-3.5 py-1.5 bg-black/40 border-b border-white/10 text-[10px] text-gray-400 font-bold uppercase select-none"><span>${language}</span><button class="code-copy-btn p-1 hover:text-white rounded hover:bg-white/10 transition-colors flex items-center gap-1 cursor-pointer text-[10px]" type="button" title="复制代码"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg><span class="copy-status-text">复制</span></button></div><pre class="p-3 text-xs overflow-x-auto text-[var(--theme-text-code)] leading-relaxed m-0 select-text cursor-text">${codeContent}</pre></div>`;
    },
    codespan({ text }) {
      return `<code class="px-1.5 py-0.5 rounded bg-[var(--theme-border-subtle)] font-mono text-[11px] text-[var(--theme-primary)] font-semibold">${text}</code>`;
    },
  },
});

export function renderMarkdown(content: string): string {
  if (!content) return "";
  try {
    const rawHtml = marked.parse(content, { async: false }) as string;
    if (typeof window !== "undefined" && DOMPurify && typeof DOMPurify.sanitize === "function") {
      return DOMPurify.sanitize(rawHtml, {
        ADD_TAGS: ["button", "svg", "path", "rect", "polyline", "line"],
        ADD_ATTR: ["target", "viewBox", "fill", "stroke", "stroke-width", "type"],
      });
    }
    return rawHtml;
  } catch (err) {
    console.error("Markdown parse error:", err);
    return content;
  }
}
