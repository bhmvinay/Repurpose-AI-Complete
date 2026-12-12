"use client";
import React from "react";

interface MarkdownMessageProps {
  content: string;
  className?: string;
}

export function MarkdownMessage({ content, className = "" }: MarkdownMessageProps) {
  if (!content) return null;

  // Split content into blocks by double newlines or distinct list/heading lines
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let currentList: { type: "ul" | "ol"; items: string[] } | null = null;
  let codeBlockBuffer: { lang: string; lines: string[] } | null = null;

  const flushList = (key: string) => {
    if (!currentList) return;
    const ListTag = currentList.type;
    const items = currentList.items;
    currentList = null;

    blocks.push(
      <ListTag
        key={key}
        className={
          ListTag === "ul"
            ? "list-disc pl-4 space-y-1.5 my-2"
            : "list-decimal pl-4 space-y-1.5 my-2"
        }
      >
        {items.map((it, idx) => (
          <li key={idx} className="leading-relaxed">
            {renderInlineMarkdown(it)}
          </li>
        ))}
      </ListTag>
    );
  };

  for (let i = 0; i < lines.length; i++) {
    const rawLine = lines[i];
    const trimmed = rawLine.trim();

    // 1. Code blocks ```
    if (trimmed.startsWith("```")) {
      if (codeBlockBuffer) {
        // End code block
        const codeText = codeBlockBuffer.lines.join("\n");
        blocks.push(
          <div key={`code-${i}`} className="my-2 rounded-lg bg-black/40 border border-border/60 p-2.5 font-mono text-[11px] overflow-x-auto text-emerald-300">
            <code>{codeText}</code>
          </div>
        );
        codeBlockBuffer = null;
      } else {
        flushList(`list-before-code-${i}`);
        const lang = trimmed.slice(3).trim();
        codeBlockBuffer = { lang, lines: [] };
      }
      continue;
    }

    if (codeBlockBuffer) {
      codeBlockBuffer.lines.push(rawLine);
      continue;
    }

    // Empty line
    if (!trimmed) {
      flushList(`list-before-empty-${i}`);
      continue;
    }

    // 2. Headings
    if (trimmed.startsWith("### ")) {
      flushList(`list-h3-${i}`);
      blocks.push(
        <h4 key={`h3-${i}`} className="font-semibold text-foreground text-xs mt-3 mb-1">
          {renderInlineMarkdown(trimmed.slice(4))}
        </h4>
      );
      continue;
    }
    if (trimmed.startsWith("## ")) {
      flushList(`list-h2-${i}`);
      blocks.push(
        <h3 key={`h2-${i}`} className="font-bold text-foreground text-sm mt-3.5 mb-1.5">
          {renderInlineMarkdown(trimmed.slice(3))}
        </h3>
      );
      continue;
    }

    // 3. Bullet lists (- or * or •)
    const bulletMatch = trimmed.match(/^([•\-\*])\s+(.+)$/);
    if (bulletMatch) {
      if (!currentList || currentList.type !== "ul") {
        flushList(`list-before-ul-${i}`);
        currentList = { type: "ul", items: [] };
      }
      currentList.items.push(bulletMatch[2]);
      continue;
    }

    // 4. Numbered list (1. 2. etc.)
    const numberMatch = trimmed.match(/^(\d+)\.\s+(.+)$/);
    if (numberMatch) {
      if (!currentList || currentList.type !== "ol") {
        flushList(`list-before-ol-${i}`);
        currentList = { type: "ol", items: [] };
      }
      currentList.items.push(numberMatch[2]);
      continue;
    }

    // Normal paragraph line
    flushList(`list-p-${i}`);
    blocks.push(
      <p key={`p-${i}`} className="leading-relaxed mb-2 last:mb-0">
        {renderInlineMarkdown(trimmed)}
      </p>
    );
  }

  // Flush any trailing list
  flushList("list-end");

  return <div className={`space-y-1 text-xs leading-relaxed ${className}`}>{blocks}</div>;
}

/**
 * Safely parse inline markdown:
 * - **bold** and __bold__
 * - `code`
 * - [label](url)
 * - *italic* and _italic_
 */
function renderInlineMarkdown(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  let remaining = text;
  let keyIdx = 0;

  // Regex tokens: **bold**, `code`, [link](url), *italic*
  const pattern = /(\*\*(.*?)\*\*|__(.*?)__|`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)|\*([^*]+)\*|_([^_]+)_)/;

  while (remaining) {
    const match = remaining.match(pattern);
    if (!match || match.index === undefined) {
      parts.push(remaining);
      break;
    }

    if (match.index > 0) {
      parts.push(remaining.substring(0, match.index));
    }

    const fullMatch = match[0];

    if (fullMatch.startsWith("**") && fullMatch.endsWith("**")) {
      // Bold
      const inner = match[2];
      parts.push(
        <strong key={`b-${keyIdx++}`} className="font-semibold text-foreground">
          {inner}
        </strong>
      );
    } else if (fullMatch.startsWith("__") && fullMatch.endsWith("__")) {
      // Bold
      const inner = match[3];
      parts.push(
        <strong key={`b-${keyIdx++}`} className="font-semibold text-foreground">
          {inner}
        </strong>
      );
    } else if (fullMatch.startsWith("`") && fullMatch.endsWith("`")) {
      // Inline code
      const inner = match[4];
      parts.push(
        <code
          key={`c-${keyIdx++}`}
          className="rounded bg-secondary/80 px-1 py-0.5 font-mono text-[11px] text-pink-400 border border-border/50"
        >
          {inner}
        </code>
      );
    } else if (fullMatch.startsWith("[")) {
      // Link
      const label = match[5];
      const url = match[6];
      parts.push(
        <a
          key={`a-${keyIdx++}`}
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-primary underline hover:text-accent font-medium inline-flex items-center gap-0.5"
        >
          {label}
        </a>
      );
    } else if (fullMatch.startsWith("*") && fullMatch.endsWith("*")) {
      // Italic
      const inner = match[7];
      parts.push(
        <em key={`i-${keyIdx++}`} className="italic text-foreground/90">
          {inner}
        </em>
      );
    } else if (fullMatch.startsWith("_") && fullMatch.endsWith("_")) {
      // Italic
      const inner = match[8];
      parts.push(
        <em key={`i-${keyIdx++}`} className="italic text-foreground/90">
          {inner}
        </em>
      );
    }

    remaining = remaining.substring(match.index + fullMatch.length);
  }

  return parts;
}
