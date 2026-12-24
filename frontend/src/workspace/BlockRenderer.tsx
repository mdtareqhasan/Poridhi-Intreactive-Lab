import type { Block, CheckResponse, SessionStep } from '../api/types';
import { Markdown } from './markdown';
import { CodeBlock, OutputBlock } from './blocks/CodeBlock';
import { CheckCard } from './blocks/CheckCard';
import { QuizBlock } from './blocks/QuizBlock';
import { Exhibit } from './Exhibit';
import { Icon } from '../components/Icon';
import type { TerminalBridge } from '../state/terminalBridge';

export interface RenderCtx {
  specVersion: number;
  stepId: string;
  stepStatus?: SessionStep;
  lastCheck?: CheckResponse | null;
  checkPending?: boolean;
  bridge?: TerminalBridge;
  onVerify?: (stepId: string) => void;
  onCopy?: (text: string) => void;
  onToast?: (message: string) => void;
  onQuiz?: (blockId: string, choice: number) => Promise<boolean>;
  /** Commands shown in the step's Verification Status card. */
  stepCommands: string[];
  /** Registered check ids on this step; 0 = guide-only (no Verify button). */
  checkCount?: number;
}

/** §4.3 registry — switch on block.type; unknown types render an explicit card, never vanish. */
export function BlockRenderer({ block, ctx }: { block: Block; ctx: RenderCtx }) {
  switch (block.type) {
    case 'heading': {
      const level = Math.min(Math.max(block.level ?? 2, 2), 4);
      const Tag = `h${level}` as 'h2' | 'h3' | 'h4';
      return <Tag>{block.text}</Tag>;
    }
    case 'text':
      return <Markdown md={block.md ?? block.text ?? ''} idPrefix={block.id ?? 'text'} />;
    case 'list':
      return (
        <ul>
          {(block.items ?? []).map((item, i) => (
            <li key={i}>
              <Markdown md={item} idPrefix={`li${i}`} />
            </li>
          ))}
        </ul>
      );
    case 'command':
      return (
        <CodeBlock
          code={block.code ?? ''}
          lang={block.lang ?? 'bash'}
          runnable
          bridge={ctx.bridge}
          onToast={ctx.onToast}
        />
      );
    case 'code':
      return <CodeBlock code={block.code ?? ''} lang={block.lang ?? 'text'} onToast={ctx.onToast} />;
    case 'output':
      return <OutputBlock code={block.code ?? ''} />;
    case 'callout':
      return (
        <div className={`callout ${block.variant === 'info' ? 'info' : ''}`}>
          <Icon name={block.variant === 'info' ? 'circle' : 'alert'} size={15} />
          <div>
            <Markdown md={block.text ?? ''} idPrefix={block.id ?? 'callout'} />
          </div>
        </div>
      );
    case 'table':
      return (
        <table className="guide-table">
          <thead>
            <tr>
              {(block.header ?? []).map((h, i) => (
                <th key={i}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(block.rows ?? []).map((row, r) => (
              <tr key={r}>
                {row.map((cell, c) => (
                  <td key={c}>
                    <Markdown md={cell} idPrefix={`t${r}-${c}`} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
    case 'image':
    case 'diagram': {
      if (block.exhibit) return <Exhibit id={block.exhibit} />;
      if (block.image) {
        return (
          <figure className="figure-frame">
            <img src={block.image} alt={block.alt ?? ''} />
          </figure>
        );
      }
      return <UnsupportedCard block={block} specVersion={ctx.specVersion} />;
    }
    case 'quiz':
      return <QuizBlock block={block} onSubmit={ctx.onQuiz} />;
    case 'checkCard':
      return (
        <CheckCard
          step={ctx.stepStatus}
          commands={ctx.stepCommands}
          lastResult={ctx.lastCheck ?? null}
          pending={ctx.checkPending}
          checkCount={ctx.checkCount}
          onVerify={() => ctx.onVerify?.(ctx.stepId)}
          onCopy={ctx.onCopy}
        />
      );
    default:
      return <UnsupportedCard block={block} specVersion={ctx.specVersion} />;
  }
}

function UnsupportedCard({ block, specVersion }: { block: Block; specVersion: number }) {
  return (
    <div className="unsupported-block">
      <strong>Unsupported block</strong> — type <code className="mono">{String(block.type)}</code>, spec version{' '}
      <code className="mono">{specVersion}</code>. This guide was written for a newer renderer.
    </div>
  );
}
