/* Minimal markdown renderer for the subset our reports emit:
   #/##/### headings, '- ' bullets, **bold**, and paragraphs. No external dependency. */
import * as React from "react";

function renderInline(text: string, keyPrefix: string): React.ReactNode[] {
  // Split on **bold** and [text](url) links, keeping the delimiters.
  const parts = text.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/g);
  return parts.map((p, i) => {
    if (p.startsWith("**") && p.endsWith("**")) {
      return (
        <strong key={`${keyPrefix}-${i}`} className="font-semibold text-ink">
          {p.slice(2, -2)}
        </strong>
      );
    }
    const link = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(p);
    if (link) {
      return (
        <a
          key={`${keyPrefix}-${i}`}
          href={link[2]}
          target="_blank"
          rel="noopener noreferrer"
          className="font-medium text-accent underline underline-offset-2 hover:text-accent/80"
        >
          {link[1]}
        </a>
      );
    }
    return <React.Fragment key={`${keyPrefix}-${i}`}>{p}</React.Fragment>;
  });
}

export function Markdown({ content }: { content: string }) {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let bullets: string[] = [];
  let key = 0;

  const flush = () => {
    if (bullets.length) {
      const items = [...bullets];
      blocks.push(
        <ul key={`ul-${key++}`} className="my-3 ml-5 list-disc space-y-1.5 text-sm text-ink-soft">
          {items.map((b, i) => (
            <li key={i}>{renderInline(b, `li-${key}-${i}`)}</li>
          ))}
        </ul>,
      );
      bullets = [];
    }
  };

  for (const raw of lines) {
    const line = raw.trimEnd();
    if (!line.trim()) {
      flush();
      continue;
    }
    if (line.startsWith("### ")) {
      flush();
      blocks.push(
        <h3 key={`h-${key++}`} className="mt-5 mb-1.5 text-sm font-semibold text-ink-soft">
          {renderInline(line.slice(4), `h3-${key}`)}
        </h3>,
      );
    } else if (line.startsWith("## ")) {
      flush();
      blocks.push(
        <h2 key={`h-${key++}`} className="mt-7 mb-2 text-lg font-semibold text-ink">
          {renderInline(line.slice(3), `h2-${key}`)}
        </h2>,
      );
    } else if (line.startsWith("# ")) {
      flush();
      blocks.push(
        <h1 key={`h-${key++}`} className="mb-3 text-xl font-bold text-ink">
          {renderInline(line.slice(2), `h1-${key}`)}
        </h1>,
      );
    } else if (line.startsWith("> ")) {
      flush();
      blocks.push(
        <p key={`q-${key++}`} className="my-2 border-l-2 border-accent pl-3 text-sm italic text-muted">
          {renderInline(line.slice(2), `q-${key}`)}
        </p>,
      );
    } else if (/^[-*]\s/.test(line.trim())) {
      bullets.push(line.trim().replace(/^[-*]\s/, ""));
    } else {
      flush();
      blocks.push(
        <p key={`p-${key++}`} className="my-2 text-sm leading-relaxed text-ink-soft">
          {renderInline(line, `p-${key}`)}
        </p>,
      );
    }
  }
  flush();
  return <div>{blocks}</div>;
}
