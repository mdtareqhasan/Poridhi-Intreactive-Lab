import { useCallback, useEffect, useRef, useState } from 'react';
import { getExhibit, type ExhibitDef } from '../exhibits/registry';
import { Icon } from '../components/Icon';
import './exhibit.css';

interface Props {
  id: string;
}

const AUTOPLAY_MS = 2800;

/**
 * Feluda-style stepper (§5.3): header row, stage, side narration with witnesses,
 * caption, sr-only textVersion. Keyboard ←/→ when focused; autoplay pauses on
 * hover/focus and is disabled entirely under prefers-reduced-motion.
 */
export function Exhibit({ id }: Props) {
  const def = getExhibit(id);
  const [stepIndex, setStepIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const reducedMotion = usePrefersReducedMotion();

  const steps = def?.steps ?? [];
  const total = steps.length;

  const go = useCallback(
    (delta: number) => setStepIndex((i) => (total ? (i + delta + total) % total : 0)),
    [total],
  );

  useEffect(() => {
    if (!playing || reducedMotion || hovered || focused || total < 2) return;
    const timer = window.setInterval(() => setStepIndex((i) => (i + 1) % total), AUTOPLAY_MS);
    return () => window.clearInterval(timer);
  }, [playing, reducedMotion, hovered, focused, total]);

  if (!def) {
    return (
      <div className="unsupported-block">
        <strong>Missing exhibit</strong> — <code className="mono">{id}</code> is not in the exhibit registry.
      </div>
    );
  }

  const step = steps[stepIndex];

  return (
    <div
      className="exhibit"
      ref={rootRef}
      tabIndex={0}
      role="group"
      aria-label={`Exhibit ${def.letter} — ${def.title}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight') {
          e.preventDefault();
          go(1);
        } else if (e.key === 'ArrowLeft') {
          e.preventDefault();
          go(-1);
        }
      }}
    >
      <div className="exhibit-head">
        <span className="letter">EXHIBIT {def.letter}</span>
        <span>{def.title}</span>
        <div className="controls">
          {!reducedMotion && (
            <button
              aria-label={playing ? 'Pause exhibit' : 'Play exhibit'}
              onClick={() => setPlaying((p) => !p)}
            >
              <Icon name={playing ? 'pause' : 'play'} size={13} />
            </button>
          )}
          <button aria-label="Previous step" onClick={() => go(-1)}>
            <Icon name="chevronLeft" size={14} />
          </button>
          <button aria-label="Next step" onClick={() => go(1)}>
            <Icon name="chevronRight" size={14} />
          </button>
          <span className="dots" aria-hidden="true">
            {steps.map((s, i) => (
              <i key={s.id} className={i === stepIndex ? 'on' : undefined} />
            ))}
          </span>
          <span className="counter" aria-live="polite">
            {stepIndex + 1} / {total}
          </span>
        </div>
      </div>

      <div className="exhibit-stage">
        <ExhibitStage def={def} stepIndex={stepIndex} />
      </div>

      <div className="exhibit-side">
        <div className="step-title">{step.title}</div>
        <div className="narration">{step.narration}</div>
        {step.witnesses && (
          <dl className="exhibit-witnesses">
            {Object.entries(step.witnesses).map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        )}
      </div>

      <div className="exhibit-caption">{def.caption}</div>
      <p className="sr-only">
        {def.textVersion} Current step {stepIndex + 1} of {total}: {step.title}. {step.narration}
      </p>
    </div>
  );
}

function ExhibitStage({ def, stepIndex }: { def: ExhibitDef; stepIndex: number }) {
  const Stage = def.Stage;
  return <Stage stepIndex={stepIndex} />;
}

export function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(
    () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  );
  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    const handler = () => setReduced(mq.matches);
    mq.addEventListener('change', handler);
    return () => mq.removeEventListener('change', handler);
  }, []);
  return reduced;
}
