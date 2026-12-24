import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api/client';
import type { LabSpec } from '../api/types';
import { Icon } from '../components/Icon';
import './grid.css';

/** Lab details page — the card “Details” target (§3.1). */
export function LabDetailsPage() {
  const { labId = '' } = useParams();
  const [spec, setSpec] = useState<LabSpec | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<LabSpec>(`/labs/${labId}/spec`)
      .then(setSpec)
      .catch((e: Error) => setError(e.message));
  }, [labId]);

  if (error) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">{error}</div>
      </div>
    );
  }
  if (!spec) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">Loading lab…</div>
      </div>
    );
  }

  const { lab } = spec;

  return (
    <div className="page">
      <div className="crumbs">
        <Link to="/app/lab-groups">Lab groups</Link>
        <span className="sep">/</span>
        <Link to={`/app/lab-groups/puku-lab-test/${lab.module}?state=grid`}>{lab.module}</Link>
        <span className="sep">/</span>
        <span>{lab.id}</span>
      </div>

      <div className="page-title-row">
        <span className="chip">{lab.category}</span>
        <h1 className="page-title">{lab.title}</h1>
      </div>
      <p className="page-sub">
        {lab.level} · {lab.durationMin} min · {spec.steps.length} steps · environment profile{' '}
        <code className="mono">{lab.environment.profile}</code>
      </p>

      <div className="lab-layout" style={{ marginTop: 24 }}>
        <div className="details-panel">
          <h2>Objectives</h2>
          <ul className="details-objectives">
            {lab.objectives.map((o) => (
              <li key={o}>{o}</li>
            ))}
          </ul>

          <h2 style={{ marginTop: 22 }}>Steps</h2>
          <ol className="details-steps">
            {spec.steps.map((step, i) => (
              <li key={step.id}>
                <span className="mono" style={{ color: 'var(--c-accent)' }}>
                  {String(i + 1).padStart(2, '0')}
                </span>
                <span>{step.title}</span>
                <span className="chip" style={{ marginLeft: 'auto' }}>
                  {step.checks.length} checks
                </span>
              </li>
            ))}
          </ol>
        </div>

        <aside className="modules-card">
          <h2>Actions</h2>
          <div className="lab-actions" style={{ flexDirection: 'column' }}>
            <Link className="btn btn-primary sheen" to={`/lab/${lab.id}`}>
              Start lab
            </Link>
            <Link className="btn" to={`/preview/${lab.id}`}>
              <Icon name="file" size={14} />
              Preview guide
            </Link>
          </div>
          <p className="micro" style={{ marginTop: 14, lineHeight: '16px' }}>
            Preview renders the spec with no session.
          </p>
        </aside>
      </div>
    </div>
  );
}
