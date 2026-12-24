import { useEffect, useState } from 'react';
import { api } from '../api/client';

interface Props {
  sessionId: string | null;
  /** Workspace files come from the session's profile, never hardcoded (§0B.3). */
  filesEndpoint?: string;
}

interface SessionFile {
  path: string;
  content: string;
}

/** Puku editor — MVP depth = file viewer (open question §18.6 kept minimal). */
export function EditorPane({ sessionId }: Props) {
  const [files, setFiles] = useState<SessionFile[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) {
      setFiles([]);
      return;
    }
    api
      .get<{ files: SessionFile[] }>(`/sessions/${sessionId}/files`)
      .then((r) => {
        setFiles(r.files);
        setActive(r.files[0]?.path ?? null);
      })
      .catch((e: Error) => setError(e.message));
  }, [sessionId]);

  const current = files.find((f) => f.path === active);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: 0, flex: 1 }}>
      <div className="pane-bar">
        <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--c-ink-3)' }}>
          {files.length} files in your workspace
        </span>
      </div>
      <div style={{ display: 'flex', minHeight: 0, flex: 1 }}>
        <div
          style={{
            width: 180,
            borderRight: '1px solid var(--c-line-soft)',
            padding: 8,
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
          }}
        >
          {error && <div className="micro">{error}</div>}
          {!error && files.length === 0 && <div className="micro">No session — start the lab.</div>}
          {files.map((f) => (
            <button
              key={f.path}
              className="tab"
              style={{ justifyContent: 'flex-start', background: f.path === active ? 'var(--c-raised)' : undefined }}
              onClick={() => setActive(f.path)}
            >
              {f.path}
            </button>
          ))}
        </div>
        <pre
          className="mono"
          style={{
            margin: 0,
            padding: 12,
            flex: 1,
            background: 'var(--c-terminal)',
            color: 'var(--c-ink)',
            fontFamily: 'var(--font-mono)',
            fontSize: 13,
            lineHeight: '20px',
            overflow: 'auto',
          }}
        >
          {current?.content ?? ''}
        </pre>
      </div>
    </div>
  );
}
