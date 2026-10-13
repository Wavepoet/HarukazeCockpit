/**
 * Client-side Markdown skill parser and metadata extractor.
 */

export interface ParsedSkillMetadata {
  id: string;
  name: string;
  description: string;
  content: string;
}

/**
 * Validate and parse a Markdown (.md) skill file text.
 * Throws Error if empty or missing required metadata.
 */
export function parseSkillMarkdown(rawText: string, fileName?: string): ParsedSkillMetadata {
  if (!rawText || !rawText.trim()) {
    throw new Error("EMPTY_CONTENT");
  }

  let name = "";
  let description = "";
  let bodyContent = rawText.trim();

  // 1. Check YAML frontmatter: --- ... ---
  const frontmatterMatch = rawText.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (frontmatterMatch) {
    const yamlBlock = frontmatterMatch[1];
    bodyContent = frontmatterMatch[2].trim();

    // Extract name
    const nameMatch = yamlBlock.match(/^name:\s*["']?(.*?)["']?$/m);
    if (nameMatch && nameMatch[1].trim()) {
      name = nameMatch[1].trim();
    }

    // Extract description
    const descMatch = yamlBlock.match(/^description:\s*["']?(.*?)["']?$/m);
    if (descMatch && descMatch[1].trim()) {
      description = descMatch[1].trim();
    }
  }

  // 2. Fallback to Markdown headings for title
  if (!name) {
    const h1Match = bodyContent.match(/^#\s+(.+)$/m);
    if (h1Match && h1Match[1].trim()) {
      name = h1Match[1].trim();
    }
  }

  // 3. Fallback to blockquote or leading paragraph for description
  if (!description) {
    const quoteMatch = bodyContent.match(/^>\s*(.+)$/m);
    if (quoteMatch && quoteMatch[1].trim()) {
      description = quoteMatch[1].trim();
    } else {
      const lines = bodyContent
        .split("\n")
        .map((l) => l.trim())
        .filter((l) => l && !l.startsWith("#"));
      if (lines.length > 0) {
        description = lines[0].slice(0, 120);
      }
    }
  }

  // Fallback to filename if available and name still empty
  if (!name && fileName) {
    const cleaned = fileName.replace(/\.md$/i, "").trim();
    if (cleaned) {
      name = cleaned;
    }
  }

  if (!name) {
    throw new Error("MISSING_METADATA");
  }

  const generatedId = `custom-${name
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "") || Date.now()}`;

  return {
    id: generatedId,
    name,
    description: description || "自定义导入技能",
    content: bodyContent || rawText,
  };
}
