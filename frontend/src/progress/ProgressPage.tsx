import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import '../styles/guide.css';
import '../styles/workspace.css';
import './progress.css';

interface LabProgress {
  labId: string;
  title: string;
  category: string;
  module: string;
  status: 'completed' | 'in_progress' | 'not_started';
  stepsPassed: number;
  totalSteps: number;
  attempts: number;
  conceptScore: number | null;
  conceptTotal: number | null;
  lastActivityAt: string | null;
}

interface ProgressOut {
  labs: LabProgress[];
  totals: {
    labsCompleted: number;
    labsStarted: number;
    stepsPassed: number;
    totalAttempts: number;
    totalTimeMs: number;
  };
}

function fmtTime(ms: number): string {
  const mins = Math.round(ms / 60000);
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  return `${h}h ${mins % 60}m`;
}

/** My progress (§2 report step 5): completion tracked per lab from real checks. */
export function ProgressPage() {
  const [data, setData] = useState<ProgressOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<ProgressOut>('/progress')
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">{error}</div>
      </div>
    );
  }
  if (!data) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">Loading progress…</div>
      </div>
    );
  }

  const stats: Array<[string, string]> = [
    ['Labs completed', `${data.totals.labsCompleted}`],
    ['Steps passed', `${data.totals.stepsPassed}`],
    ['Total attempts', `${data.totals.totalAttempts}`],
    ['Time in labs', fmtTime(data.totals.totalTimeMs)],
  ];

  return (
    <div className="page">
      <div className="crumbs">
        <Link to="/app/lab-groups">Lab groups</Link>
        <span className="sep">/</span>
        <span>My progress</span>
      </div>
      <h1 className="page-title">My progress</h1>
      <p className="page-sub">Completion comes from machine checks inside your lab containers — not clicks.</p>

      <div className="progress-stats">
        {stats.map(([label, value]) => (
          <div key={label} className="progress-stat">
            <span className="micro">{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>

      <div className="details-panel" style={{ marginTop: 18 }}>
        <h2>Per-lab results</h2>
        {data.labs.length === 0 ? (
          <p style={{ color: 'var(--c-ink-3)' }}>
            No labs yet.{' '}
            <Link to="/app/lab-groups" style={{ color: 'var(--c-accent-text)' }}>
              Browse lab groups
            </Link>{' '}
            and start your first one.
          </p>
        ) : (
          <table className="guide-table">
            <thead>
              <tr>
                <th>Lab</th>
                <th>Status</th>
                <th>Steps</th>
                <th>Attempts</th>
                <th>Concept</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.labs.map((l) => {
                const pct = l.totalSteps ? Math.round((l.stepsPassed / l.totalSteps) * 100) : 0;
                return (
                  <tr key={l.labId}>
                    <td>
                      <Link to={`/app/labs/${l.labId}`}>{l.title}</Link>
                      <div className="micro" style={{ marginTop: 2 }}>
                        {l.module}
                      </div>
                    </td>
                    <td>
                      <span
                        className={`dot ${l.status === 'completed' ? 'dot-success' : l.status === 'in_progress' ? 'dot-warning' : ''}`}
                      />{' '}
                      {l.status.replace('_', ' ')}
                    </td>
                    <td>
                      <span className="mono">
                        {l.stepsPassed}/{l.totalSteps}
                      </span>
                      <span className="p-bar" aria-hidden="true">
                        <i style={{ width: `${pct}%` }} />
                      </span>
                    </td>
                    <td className="mono">{l.attempts}</td>
                    <td className="mono">
                      {l.conceptScore === null ? '—' : `${l.conceptScore} / ${l.conceptTotal}`}
                    </td>
                    <td>
                      <Link className="btn" to={l.status === 'not_started' ? `/app/labs/${l.labId}` : `/lab/${l.labId}`}>
                        {l.status === 'completed' ? 'Redo lab' : l.status === 'in_progress' ? 'Continue' : 'Start'}
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
