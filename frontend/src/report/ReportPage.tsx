import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api/client';
import type { LabSpec, ReportOut } from '../api/types';
import { QuizBlock } from '../workspace/blocks/QuizBlock';
import '../styles/guide.css';
import '../styles/workspace.css';

/** Lab report + concept check (S2 step 5: completion ≠ understanding). */
export function ReportPage() {
  const { labId = '' } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState<ReportOut | null>(null);
  const [spec, setSpec] = useState<LabSpec | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Browser back from the report goes to the module lab list (not back into the
  // ended workspace/terminal): seed one guard history entry, then intercept popstate.
  const modulePath = spec
    ? `/app/lab-groups/puku-lab-test/${spec.lab.module}?state=grid`
    : '/app/lab-groups';
  const modulePathRef = useRef(modulePath);
  useEffect(() => {
    modulePathRef.current = modulePath;
  }, [modulePath]);
  useEffect(() => {
    window.history.pushState({ reportGuard: true }, '', window.location.href);
    const onPop = () => navigate(modulePathRef.current, { replace: true });
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, [navigate]);

  useEffect(() => {
    const sessionId = sessionStorage.getItem('puku:last-session');
    if (!sessionId) {
      setError('No finished session found in this browser. Complete a lab first.');
      return;
    }
    api
      .get<ReportOut>(`/sessions/${sessionId}/report`)
      .then(setReport)
      .catch((e: Error) => setError(e.message));
    api.get<LabSpec>(`/labs/${labId}/spec`).then(setSpec).catch(() => undefined);
  }, [labId]);

  if (error) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">{error}</div>
        <p style={{ marginTop: 16 }}>
          <Link className="btn" to={`/lab/${labId}`}>
            Back to the lab
          </Link>
        </p>
      </div>
    );
  }
  if (!report) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">Loading report…</div>
      </div>
    );
  }

  const quizBlocks = (spec?.steps ?? [])
    .flatMap((s) => s.blocks)
    .filter((b) => b.type === 'quiz');

  return (
    <div className="page">
      <div className="crumbs">
        <Link to="/app/lab-groups">Lab groups</Link>
        <span className="sep">/</span>
        {spec ? (
          <Link to={`/app/lab-groups/puku-lab-test/${spec.lab.module}?state=grid`}>{report.labTitle}</Link>
        ) : (
          <span>{report.labTitle}</span>
        )}
        <span className="sep">/</span>
        <span>report</span>
      </div>

      <h1 className="page-title">Lab report</h1>
      <p className="page-sub">
        {report.labTitle} · session {report.sessionId.slice(0, 12)} · state {report.state}
      </p>
      <p style={{ marginTop: 14, display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        <Link
          className="btn btn-primary"
          to={spec ? `/app/lab-groups/puku-lab-test/${spec.lab.module}?state=grid` : '/app/lab-groups'}
        >
          ← Back to lab list
        </Link>
        <Link className="btn" to={`/lab/${labId}`}>
          Back to lab
        </Link>
      </p>

      <div className="lab-layout" style={{ marginTop: 24 }}>
        <div className="details-panel">
          <h2>Per-step results</h2>
          <table className="guide-table">
            <thead>
              <tr>
                <th>Step</th>
                <th>Status</th>
                <th>Attempts</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {report.steps.map((s) => (
                <tr key={s.id}>
                  <td>{s.title}</td>
                  <td>
                    <span className={`dot ${s.status === 'passed' ? 'dot-success' : 'dot-warning'}`} /> {s.status}
                  </td>
                  <td className="mono">{s.attempts}</td>
                  <td className="mono">{Math.round(s.timeMs / 1000)}s</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <aside className="modules-card">
          <h2>Summary</h2>
          <div className="module-name">Total lab time</div>
          <div className="module-progress">{Math.round(report.totalTimeMs / 60000)} min</div>
          <div className="module-name">Concept check</div>
          <div className="module-progress">
            {report.conceptScore === null
              ? 'not attempted'
              : `${report.conceptScore} / ${report.conceptTotal}`}
          </div>
          <p className="micro" style={{ lineHeight: '16px' }}>
            Completion and understanding are tracked separately.
          </p>
        </aside>
      </div>

      {quizBlocks.length > 0 && (
        <>
          <h2 style={{ marginTop: 32, color: 'var(--c-ink)' }}>Concept check</h2>
          {quizBlocks.map((block) => (
            <QuizBlock key={block.id} block={block} />
          ))}
        </>
      )}
    </div>
  );
}
