import { Icon } from '../../components/Icon';
import type { CheckResponse, SessionStep } from '../../api/types';

interface Props {
  step: SessionStep | undefined;
  commands: string[];
  lastResult?: CheckResponse | null;
  pending?: boolean;
  onVerify?: () => void;
  onCopy?: (cmd: string) => void;
}

const STATUS_LABEL: Record<string, string> = {
  not_started: 'Not Started',
  locked: 'Locked',
  in_progress: 'In Progress',
  passed: 'Verification Passed',
  failed: 'Check Failed',
};

const STATUS_DOT: Record<string, string> = {
  not_started: '',
  locked: '',
  in_progress: 'dot-warning',
  passed: 'dot-success',
  failed: 'dot-danger',
};

/**
 * Verification Status card (S7b + §2.4 amendment) — this IS the §9 CheckCard.
 * Verify → POST checks → chip/dot states update from evidence.
 */
export function CheckCard({ step, commands, lastResult, pending, onVerify, onCopy }: Props) {
  const status = step?.status ?? 'not_started';
  const label = STATUS_LABEL[status] ?? 'Not Started';

  return (
    <div className="check-card">
      <div className="check-status-row">
        <span className="check-label">Verification Status:</span>
        <span className={`check-chip check-${status}`}>
          <span className={`dot ${STATUS_DOT[status] ?? ''}`} />
          {label}
        </span>
        <button className="btn btn-primary check-verify" disabled={pending} onClick={onVerify}>
          {pending ? 'Checking…' : 'Verify'}
        </button>
      </div>

      {commands.length > 0 && (
        <div className="check-objectives">
          <div className="micro" style={{ marginBottom: 6 }}>
            Objectives &amp; Commands
          </div>
          {commands.map((cmd) => (
            <div className="check-command-row" key={cmd}>
              <code className="mono">{cmd}</code>
              <button className="icon-btn" aria-label={`Copy ${cmd}`} onClick={() => onCopy?.(cmd)}>
                <Icon name="copy" size={13} />
              </button>
            </div>
          ))}
        </div>
      )}

      {lastResult && (
        <div className="check-evidence">
          <div className="micro">
            Attempt {lastResult.attempt} · {lastResult.passed ? 'all checks passed' : 'not passed yet'}
          </div>
          {lastResult.results.map((r) => (
            <details key={r.checkId} className="evidence-row">
              <summary>
                <span className={`dot ${r.status === 'pass' ? 'dot-success' : 'dot-danger'}`} />
                <span className="mono">{r.checkId}</span>
                <span className="evidence-status">{r.status.toUpperCase()}</span>
              </summary>
              <div className="evidence-body mono">
                <div>argv: {r.evidence.argv.join(' ')}</div>
                <div>exit: {r.evidence.exitCode}</div>
                {r.evidence.stdout ? <pre>{r.evidence.stdout}</pre> : null}
                {r.evidence.stderr ? <pre className="err">{r.evidence.stderr}</pre> : null}
                <div>{r.evidence.durationMs} ms</div>
              </div>
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
