import { useEffect, useRef } from 'react';
import type { Block, CheckResponse, LabSpec, SessionStep } from '../api/types';
import { BlockRenderer, type RenderCtx } from './BlockRenderer';
import { Icon } from '../components/Icon';
import type { TerminalBridge } from '../state/terminalBridge';

interface Props {
  spec: LabSpec;
  steps: SessionStep[];
  activeStepId: string;
  onSelectStep: (stepId: string) => void;
  checks: Record<string, CheckResponse>;
  checkPending: string | null;
  onVerify: (stepId: string) => void;
  onCopy: (text: string) => void;
  onToast: (message: string) => void;
  onQuiz: (blockId: string, choice: number) => Promise<boolean>;
  bridge?: TerminalBridge;
}

const STATUS_LABEL: Record<string, string> = {
  not_started: 'Not started',
  locked: 'Locked',
  in_progress: 'In progress',
  passed: 'Passed',
  failed: 'Check failed',
};

function stepCommands(blocks: Block[]): string[] {
  return blocks.filter((b) => b.type === 'command' && b.code).map((b) => b.code as string);
}

/** Guide pane: 44px header + progress strip + one scrollable document with every step (§2.4).
 *  The whole lab renders top-to-bottom (like /preview); progress ticks and step-pass
 *  navigation scroll to the step section instead of swapping pages. */
export function GuidePane({
  spec,
  steps,
  activeStepId,
  onSelectStep,
  checks,
  checkPending,
  onVerify,
  onCopy,
  onToast,
  onQuiz,
  bridge,
}: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const passed = steps.filter((s) => s.status === 'passed').length;
  const active = steps.find((s) => s.id === activeStepId) ?? steps[0];

  // Tick click / auto-advance: bring the selected step section into view.
  // Only programmatic selections scroll — scrollspy-originated changes must not
  // call scrollIntoView (that ping-ponged with the observer and froze the page).
  const pendingScrollRef = useRef<string | null>(null);
  useEffect(() => {
    if (pendingScrollRef.current !== activeStepId) return;
    pendingScrollRef.current = null;
    scrollRef.current?.querySelector(`#guide-${activeStepId}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [activeStepId]);

  const selectAndScroll = (stepId: string) => {
    pendingScrollRef.current = stepId;
    onSelectStep(stepId);
  };

  // Scrollspy: as the student scrolls the guide, the active step follows —
  // the AI assistant context (stepId) tracks what they are actually reading (§8).
  useEffect(() => {
    const root = scrollRef.current;
    if (!root) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            onSelectStep(entry.target.id.replace(/^guide-/, ''));
          }
        }
      },
      { root, rootMargin: '-40% 0px -55% 0px', threshold: 0 },
    );
    for (const s of spec.steps) {
      const el = root.querySelector(`#guide-${s.id}`);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [spec, onSelectStep]);

  if (!active) return null;

  const statusOf = (stepId: string): SessionStep =>
    steps.find((s) => s.id === stepId) ?? { id: stepId, status: 'not_started', attempts: 0 };

  return (
    <section className="guide-pane" aria-label="Lab guide">
      <div className="pane-bar">
        <Icon name="file" size={15} />
        Lab guide
        <span className="spacer" />
        <button
          className="btn btn-ghost"
          style={{ height: 26 }}
          onClick={() => scrollRef.current?.requestFullscreen?.()}
        >
          <Icon name="expand" size={13} />
          Expand
        </button>
      </div>

      <div className="progress-strip">
        <span>
          {passed}/{steps.length}
        </span>
        <span>{STATUS_LABEL[active.status] ?? active.status}</span>
        <div className="ticks" role="tablist" aria-label="Steps">
          {steps.map((s, i) => {
            const pct = s.status === 'passed' ? 100 : s.status === 'failed' ? 45 : 0;
            return (
              <button
                key={s.id}
                role="tab"
                aria-selected={s.id === active.id}
                aria-label={`Step ${i + 1}: ${STATUS_LABEL[s.status] ?? s.status}`}
                className={`tick ${s.status === 'passed' ? 'passed' : ''}`}
                onClick={() => selectAndScroll(s.id)}
              >
                <i style={{ width: `${pct}%` }} />
              </button>
            );
          })}
        </div>
      </div>

      <div className="guide-scroll" ref={scrollRef}>
        <div className="guide-prose">
          <h1>{spec.lab.title}</h1>
          <p style={{ color: 'var(--c-ink-3)' }}>
            {spec.lab.level} · {spec.lab.durationMin} minutes · {spec.lab.category}
          </p>

          {spec.steps.map((specStep, stepIdx) => {
            const status = statusOf(specStep.id);
            const ctx: RenderCtx = {
              specVersion: spec.specVersion,
              stepId: specStep.id,
              stepStatus: status,
              lastCheck: checks[specStep.id] ?? null,
              checkPending: checkPending === specStep.id,
              bridge,
              onVerify,
              onCopy,
              onToast,
              onQuiz,
              stepCommands: stepCommands(specStep.blocks),
              checkCount: specStep.checks.length,
            };
            const isLast = stepIdx === spec.steps.length - 1;
            return (
              <section key={specStep.id} id={`guide-${specStep.id}`}>
                <h2>{specStep.title}</h2>
                {specStep.blocks.map((block, i) => (
                  <BlockRenderer key={block.id ?? `${specStep.id}-${i}`} block={block} ctx={ctx} />
                ))}
                {status.status === 'passed' && !isLast && (
                  <div className="callout info">
                    <Icon name="check" size={15} />
                    <div>
                      Step passed. Continue to{' '}
                      <button
                        className="btn btn-ghost"
                        style={{ height: 20, padding: '0 4px', display: 'inline-flex' }}
                        onClick={() => selectAndScroll(spec.steps[stepIdx + 1].id)}
                      >
                        the next step →
                      </button>
                    </div>
                  </div>
                )}
              </section>
            );
          })}
        </div>
      </div>
    </section>
  );
}
