import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import type { LabGroupModule } from '../api/types';
import { ModuleLogo, logoKey } from '../components/ModuleLogo';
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
      <header className="hero">
        <div className="hero-inner">
          <span className="hero-eyebrow">Interactive learning</span>
          <h1 className="page-title page-title-hero">
            <span className="title-mark" aria-hidden="true">
              <span className="title-mark-dot" />
            </span>
            Lab groups
          </h1>
          <p className="page-sub">Pick a module, then choose a lab to activate.</p>
        </div>
        <div className="hero-deco" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
      </header>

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
                <ModuleLogo
                  name={logoKey(g.group, g.module, g.title)}
                  alt={`${g.title} logo`}
                  size={34}
                  className="banner-logo"
                />
                <span className="wordmark">{g.module}</span>
              </div>
              <div className="lab-body">
                <div className="lab-title-row">
                  <h3 className="lab-title">
                    <ModuleLogo name={logoKey(g.group, g.module, g.title)} size={16} className="title-logo" />
                    <span>{g.title}</span>
                  </h3>
                  <span className="chip">{g.labs.length} labs</span>
                </div>
                <dl className="lab-stats">
                  <div>
                    <dt>Group</dt>
                    <dd className="with-logo">
                      <ModuleLogo name={g.group} size={13} className="title-logo" />
                      {g.group}
                    </dd>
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
