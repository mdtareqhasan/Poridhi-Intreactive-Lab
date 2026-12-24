import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api/client';
import type { Block, LabSpec } from '../api/types';
import { BlockRenderer, type RenderCtx } from '../workspace/BlockRenderer';
import { Icon } from '../components/Icon';
import '../styles/guide.css';

/** /preview/:labId — renders a versioned spec with NO session, container or terminal (§0B.2). */
export function PreviewPage() {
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
        <div className="empty-state dot-grid">Loading preview…</div>
      </div>
    );
  }

  return (
    <div style={{ background: 'var(--c-window)', minHeight: '100dvh' }}>
      <div className="ws-header">
        <Link className="btn btn-ghost" to={`/app/labs/${spec.lab.id}`} style={{ height: 26, padding: '0 6px' }}>
          <Icon name="arrowLeft" size={14} />
        </Link>
        <span className="ws-crumb">
          <span className="ctx">Author preview · no session /</span>
          <span className="title">{spec.lab.title}</span>
        </span>
        <div className="ws-header-right">
          <span className="chip">specVersion {spec.specVersion}</span>
          <span className="chip">profile {spec.lab.environment.profile}</span>
        </div>
      </div>

      <div className="guide-prose">
        <h1>{spec.lab.title}</h1>
        <p style={{ color: 'var(--c-ink-3)' }}>
          {spec.lab.level} · {spec.lab.durationMin} minutes · {spec.lab.category} / {spec.lab.module}
        </p>

        <h2>Objectives</h2>
        <ul>
          {spec.lab.objectives.map((o) => (
            <li key={o}>{o}</li>
          ))}
        </ul>

        {spec.steps.map((step) => {
          const ctx: RenderCtx = {
            specVersion: spec.specVersion,
            stepId: step.id,
            stepCommands: step.blocks.filter((b) => b.type === 'command' && b.code).map((b) => b.code as string),
            onToast: () => undefined,
          };
          return (
            <section key={step.id} id={step.id}>
              <h2>{step.title}</h2>
              {step.blocks.map((block: Block, i) => (
                <BlockRenderer key={block.id ?? `${step.id}-${i}`} block={block} ctx={ctx} />
              ))}
              <p className="micro">checks referenced: {step.checks.join(', ') || 'none'}</p>
            </section>
          );
        })}
      </div>
    </div>
  );
}
