import type { ReactNode } from 'react';

/**
 * Minimal markdown renderer for block `md`/`text` fields: inline code, bold,
 * italic, links, inline images, ordered/unordered lists, paragraphs.
 * No raw HTML injection — everything becomes React nodes, so source content
 * (links/images inside lists and paragraphs) renders instead of showing raw syntax.
 */
function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  // Code spans win over emphasis, and emphasis may contain code — the guide's
  // `**`pwd`** — …` bold-lead list style depends on both (§2.3/§4.3).
  // Fresh regex per call: renderInline recurses for bold/link/italic inners, and a
  // shared /g regex's lastIndex would be corrupted by the inner call (infinite loop).
  const pattern =
    /(`[^`]+`|!\[[^\]]*\]\([^)\s]+\)|\[[^\]]*\]\([^)\s]+\)|\*\*((?:[^*`]|`[^`]+`)*)\*\*|\*[^*\n]+\*|\b_[^_\n]+_\b)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let i = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) nodes.push(text.slice(lastIndex, match.index));
    const token = match[0];
    if (token.startsWith('`')) {
      nodes.push(<code key={`${keyPrefix}-c${i++}`}>{token.slice(1, -1)}</code>);
    } else if (token.startsWith('![')) {
      const m = /^!\[([^\]]*)\]\(([^)\s]+)\)$/.exec(token);
      if (m) {
        nodes.push(
          <img key={`${keyPrefix}-i${i++}`} className="md-inline-img" src={m[2]} alt={m[1]} loading="lazy" />,
        );
      }
    } else if (token.startsWith('[')) {
      const m = /^\[([^\]]*)\]\(([^)\s]+)\)$/.exec(token);
      if (m) {
        nodes.push(
          <a key={`${keyPrefix}-a${i++}`} href={m[2]} target="_blank" rel="noreferrer">
            {renderInline(m[1], `${keyPrefix}-a${i}`)}
          </a>,
        );
      }
    } else if (token.startsWith('**')) {
      const inner = token.slice(2, -2);
      nodes.push(
        <strong key={`${keyPrefix}-b${i++}`}>{renderInline(inner, `${keyPrefix}-b${i}`)}</strong>,
      );
    } else if (token.startsWith('*')) {
      nodes.push(<em key={`${keyPrefix}-e${i++}`}>{renderInline(token.slice(1, -1), `${keyPrefix}-e${i}`)}</em>);
    } else if (token.startsWith('_')) {
      nodes.push(<em key={`${keyPrefix}-e${i++}`}>{renderInline(token.slice(1, -1), `${keyPrefix}-e${i}`)}</em>);
    }
    lastIndex = match.index + token.length;
  }
  if (lastIndex < text.length) nodes.push(text.slice(lastIndex));
  return nodes;
}

export function Markdown({ md, idPrefix = 'md' }: { md: string; idPrefix?: string }) {
  const lines = md.split('\n');
  const out: ReactNode[] = [];
  let paragraph: string[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;

  const flushParagraph = () => {
    if (!paragraph.length) return;
    out.push(<p key={`${idPrefix}-p${out.length}`}>{renderInline(paragraph.join(' '), `${idPrefix}-p${out.length}`)}</p>);
    paragraph = [];
  };
  const flushList = () => {
    if (!list) return;
    const items = list.items.map((item, i) => <li key={`${idPrefix}-li${out.length}-${i}`}>{renderInline(item, `${idPrefix}-li${i}`)}</li>);
    out.push(list.ordered ? <ol key={`${idPrefix}-l${out.length}`}>{items}</ol> : <ul key={`${idPrefix}-l${out.length}`}>{items}</ul>);
    list = null;
  };

  for (const raw of lines) {
    const line = raw.trimEnd();
    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }
    const ordered = /^\s*\d+\.\s+/.exec(line);
    const bullet = /^\s*[-*]\s+/.exec(line);
    if (ordered || bullet) {
      flushParagraph();
      const orderedKind = Boolean(ordered);
      if (!list || list.ordered !== orderedKind) {
        flushList();
        list = { ordered: orderedKind, items: [] };
      }
      list.items.push(line.replace(/^\s*(\d+\.|[-*])\s+/, ''));
      continue;
    }
    flushList();
    paragraph.push(line.trim());
  }
  flushParagraph();
  flushList();

  return <>{out}</>;
}
