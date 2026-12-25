import { useEffect, useMemo, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { api } from '../api/client';
import type { LabGroupModule } from '../api/types';
import { Icon } from '../components/Icon';
import { ModuleLogo, logoKey } from '../components/ModuleLogo';
import { LabCard } from './LabCard';
import './grid.css';

/** S5 module page: meta row, search, Grid/Canvas switch, card grid + MODULES sidebar (S7a). */
export function ModulePage() {
  const { group = 'puku-lab-test', module = 'test-labs' } = useParams();
  const [params, setParams] = useSearchParams();
  const [data, setData] = useState<LabGroupModule | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [done, setDone] = useState<Record<string, boolean>>({});

  const view = params.get('state') === 'canvas' ? 'canvas' : 'grid';

  useEffect(() => {
    setData(null);
    setError(null);
    api
      .get<LabGroupModule>(`/lab-groups/${group}/${module}`)
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, [group, module]);

  // Which labs of this module the signed-in student has finished, from their progress.
  useEffect(() => {
    api
      .get<{ labs?: Array<{ labId?: string; status?: string }> }>('/progress')
      .then((res) => {
        const map: Record<string, boolean> = {};
        for (const row of res.labs ?? []) {
          if (row.labId) map[row.labId] = row.status === 'completed';
        }
        setDone(map);
      })
      .catch(() => setDone({}));
  }, []);

  const labs = useMemo(() => {
    const all = data?.labs ?? [];
    const q = query.trim().toLowerCase();
    return q ? all.filter((l) => `${l.title} ${l.category} ${l.level}`.toLowerCase().includes(q)) : all;
  }, [data, query]);

  const total = data?.labs.length ?? 0;
  const completed = (data?.labs ?? []).filter((l) => done[l.id]).length;
  const minutes = (data?.labs ?? []).reduce((sum, l) => sum + l.durationMin, 0);
  const budget = total * 40;

  if (error) {
    return (
      <div className="page">
        <div className="empty-state dot-grid">Could not load the lab grid: {error}</div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="crumbs">
        <Link to="/app/lab-groups">Lab groups</Link>
        <span className="sep">/</span>
        <span>{group}</span>
        <span className="sep">/</span>
        <span>{module}</span>
      </div>

      <header className="hero">
        <div className="hero-inner">
          <span className="hero-eyebrow">
            <ModuleLogo name={logoKey(group, module)} size={14} className="title-logo" />
            {module === 'aws' ? 'AWS' : (data?.title ?? module.replace(/-/g, ' '))}
          </span>
          <h1 className="page-title page-title-hero">
            <span className="title-mark" aria-hidden="true">
              <span className="title-mark-dot" />
            </span>
            {module === 'aws' ? 'AWS' : (data?.title ?? module.replace(/-/g, ' '))}
          </h1>
          <p className="page-sub">Choose a lab and start your hands-on learning journey.</p>
        </div>
      </header>

      <div className="meta-row">
        <span>{total} labs</span>
        <span className="bar" aria-hidden="true">
          <i style={{ width: `${total ? Math.round((completed / total) * 100) : 0}%` }} />
        </span>
        <span>{completed} of {total} labs</span>
        <span className="machine">
          <Icon name="clock" size={14} />
          {Math.max(0, budget - Math.round(minutes / 60))}h of {budget}h machine time left
        </span>
      </div>

      <div className="toolbar">
        <div className="segmented" role="group" aria-label="View mode">
          <button aria-pressed={view === 'grid'} onClick={() => setParams({ state: 'grid' })}>
            Grid
          </button>
          <button aria-pressed={view === 'canvas'} onClick={() => setParams({ state: 'canvas' })}>
            Canvas
          </button>
        </div>
        <label className="search-field">
          <Icon name="search" size={15} />
          <span className="sr-only">Search labs</span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search labs"
            type="search"
          />
        </label>
      </div>

      <div className="lab-layout">
        <div>
          {!data ? (
            <div className="empty-state dot-grid">Loading labs…</div>
          ) : labs.length === 0 ? (
            <div className="empty-state dot-grid">No lab matches “{query}”.</div>
          ) : view === 'canvas' ? (
            <div className="empty-state dot-grid">
              Canvas view is post-MVP (S5 grid states). Switch back to Grid.
            </div>
          ) : (
            <div className="lab-grid">
              {labs.map((lab, i) => (
                <LabCard key={lab.id} lab={lab} index={i} isNext={i === 0} delayMs={i * 60} />
              ))}
            </div>
          )}
        </div>

        <aside className="modules-card" aria-label="Modules">
          <h2>Modules</h2>
          <div className="module-name with-logo">
            <ModuleLogo name={logoKey(group, module)} size={15} className="title-logo" />
            Puku Lab — {module.replace('-', ' ')}
          </div>
          <div className="module-progress">
            {completed}/{total} completed
          </div>
          {(data?.labs ?? []).map((lab) => (
            <Link key={lab.id} className="module-link" to={`/app/labs/${lab.id}`} title={lab.title}>
              <span className="with-logo module-link-title">
                <ModuleLogo
                  name={logoKey(lab.category, lab.module, lab.title)}
                  size={13}
                  className="title-logo"
                />
                <span className="module-link-title-text">{lab.title}</span>
              </span>
              <span className="mono">{done[lab.id] ? 'done' : `${lab.durationMin}m`}</span>
            </Link>
          ))}
        </aside>
      </div>
    </div>
  );
}
