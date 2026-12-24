import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import type { LabGroupModule } from '../api/types';
import './grid.css';

/** Landing list of lab groups/modules (S5 entry point). */
export function LabGroupsPage() {
  const [groups, setGroups] = useState<LabGroupModule[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ groups: LabGroupModule[] }>('/lab-groups')
      .then((r) => setGroups(r.groups))
      .catch((e: Error) => setError(e.message));
  }, []);

  return (
    <div className="page">
      <h1 className="page-title">Lab groups</h1>
      <p className="page-sub">Pick a module, then choose a lab to activate.</p>

      {error ? (
        <div className="empty-state dot-grid" style={{ marginTop: 24 }}>
          Could not load lab groups: {error}
        </div>
      ) : (
        <div className="lab-grid" style={{ marginTop: 24 }}>
          {groups.map((g, i) => (
            <Link
              key={`${g.group}/${g.module}`}
              className="lab-card rise"
              style={{ animationDelay: `${i * 60}ms` }}
              to={`/app/lab-groups/${g.group}/${g.module}?state=grid`}
            >
              <div className="lab-banner">
                <span className="wordmark">{g.module}</span>
              </div>
              <div className="lab-body">
                <div className="lab-title-row">
                  <h3 className="lab-title">{g.title}</h3>
                  <span className="chip">{g.labs.length} labs</span>
                </div>
                <dl className="lab-stats">
                  <div>
                    <dt>Group</dt>
                    <dd>{g.group}</dd>
                  </div>
                  <div>
                    <dt>Total time</dt>
                    <dd>{g.labs.reduce((s, l) => s + l.durationMin, 0)}m</dd>
                  </div>
                </dl>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
