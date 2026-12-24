import { useEffect, useState } from 'react';
import { Icon } from '../components/Icon';

interface Props {
  endsAt: string | null;
  startedAt?: string | null;
}

/** Server-authoritative timer: `endsAt` only, no client drift (§3.4). */
export function TimerPill({ endsAt, startedAt }: Props) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!endsAt) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [endsAt]);

  if (!endsAt) {
    return (
      <span className="timer-pill" title="Start the lab to begin the clock">
        <Icon name="stopwatch" size={13} />
        not started
      </span>
    );
  }

  const end = new Date(endsAt).getTime();
  const start = startedAt ? new Date(startedAt).getTime() : end - 60 * 60 * 1000;
  const remaining = Math.max(0, end - now);
  const totalSpan = Math.max(1, end - start);
  const pct = Math.max(0, Math.min(100, (remaining / totalSpan) * 100));
  const minutes = Math.floor(remaining / 60000);
  const seconds = Math.floor((remaining % 60000) / 1000);
  const label = minutes >= 60 ? `${Math.floor(minutes / 60)}h ${minutes % 60}m left` : `${minutes}m ${seconds}s left`;

  return (
    <span className={`timer-pill ${pct < 10 ? 'warn' : ''}`} title={label}>
      <Icon name="stopwatch" size={13} />
      <span className="mono">{label}</span>
      <span className="bar" aria-hidden="true">
        <i style={{ width: `${pct}%` }} />
      </span>
    </span>
  );
}
