import { useEffect, useState, type ChangeEvent } from 'react';
import { api, ApiError } from '../api/client';
import type { AdminLabDetail, AdminLabDoc, AdminSaveResult } from '../api/types';
import './admin.css';

/** Admin panel (§4.4): authored lab content lives in the database, not on disk.
 *  Upload or paste a lab.yaml, validate it, publish a version. Author/admin role only. */
export function AdminPage() {
  const [docs, setDocs] = useState<AdminLabDoc[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [yaml, setYaml] = useState('');
  const [problems, setProblems] = useState<string[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [version, setVersion] = useState('1.0.0');
  const [users, setUsers] = useState<Array<{ id: string; email: string; role: string }>>([]);
  const [resetPw, setResetPw] = useState<Record<string, string>>({});
  const [userMessage, setUserMessage] = useState<string | null>(null);

  async function refresh() {
    try {
      const res = await api.get<{ labs: AdminLabDoc[] }>('/admin/labs');
      setDocs(res.labs);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 403 ? 'Author or admin role required.' : (e as Error).message);
    }
    try {
      const res = await api.get<{ users: Array<{ id: string; email: string; role: string }> }>('/auth/admin/users');
      setUsers(res.users);
    } catch {
      setUsers([]);
    }
  }

  async function resetPassword(email: string) {
    const password = (resetPw[email] ?? '').trim();
    if (password.length < 4) {
      setUserMessage(`Password for ${email} needs at least 4 characters.`);
      return;
    }
    try {
      await api.post('/auth/admin/users/reset-password', { email, password });
      setUserMessage(`Password reset for ${email} — they can sign in with the new password now.`);
      setResetPw((p) => ({ ...p, [email]: '' }));
    } catch (e) {
      setUserMessage(e instanceof Error ? e.message : 'password reset failed');
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function open(id: string) {
    setSelected(id);
    setMessage(null);
    setError(null);
    try {
      const detail = await api.get<AdminLabDetail>(`/admin/labs/${id}`);
      setYaml(detail.yaml);
      setProblems([]);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    file.text().then((text) => {
      setYaml(text);
      setMessage(`Loaded ${file.name}`);
    });
  }

  function idFromYaml(text: string): string | null {
    const match = /^\s{2}id:\s*([a-z0-9][a-z0-9-]*)\s*$/m.exec(text);
    return match ? match[1] : null;
  }

  async function save() {
    setBusy(true);
    setError(null);
    setMessage(null);
    setProblems([]);
    try {
      const id = selected ?? idFromYaml(yaml);
      if (!id) {
        setError('Could not find lab.id in the YAML — add "id:" under "lab:".');
        return;
      }
      const res = await api.put<AdminSaveResult>(`/admin/labs/${id}`, { yaml });
      setSelected(res.id);
      setProblems(res.problems);
      setMessage(`Saved ${res.id} (status: ${res.status})`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'save failed');
    } finally {
      setBusy(false);
    }
  }

  async function publish() {
    const id = selected ?? idFromYaml(yaml);
    if (!id) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await api.post<{ labId: string; version: string; sha256: string }>(
        `/admin/labs/${id}/publish`,
        { version },
      );
      setMessage(`Published ${res.labId} v${res.version} (${res.sha256.slice(0, 12)}…)`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'publish failed');
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!window.confirm(`Delete the stored document ${id}?`)) return;
    setBusy(true);
    try {
      await api.delete(`/admin/labs/${id}`);
      if (selected === id) {
        setSelected(null);
        setYaml('');
      }
      setMessage(`Deleted ${id}`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'delete failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="admin-page">
      <header className="admin-head">
        <h1>Admin · Lab content</h1>
        <p>Documents are stored in the database. Upload a lab.yaml, validate it, then publish a version.</p>
      </header>

      <div className="admin-grid">
        <aside className="admin-list">
          <h2>Stored labs ({docs.length})</h2>
          {docs.map((doc) => (
            <div key={doc.id} className={`admin-row${selected === doc.id ? ' active' : ''}`}>
              <button type="button" className="admin-open" onClick={() => void open(doc.id)}>
                <strong>{doc.title || doc.id}</strong>
                <span>
                  {doc.module} · {doc.status}
                  {doc.latestVersion ? ` · v${doc.latestVersion}` : ''}
                </span>
              </button>
              <button
                type="button"
                className="admin-del"
                aria-label={`Delete ${doc.id}`}
                onClick={() => void remove(doc.id)}
              >
                ×
              </button>
            </div>
          ))}
          {docs.length === 0 && <p className="admin-empty">No documents yet.</p>}
        </aside>

        <section className="admin-editor">
          <div className="admin-toolbar">
            <label className="admin-file">
              Upload lab.yaml
              <input type="file" accept=".yaml,.yml,text/yaml" onChange={onFile} />
            </label>
            <label className="admin-version">
              Version
              <input value={version} onChange={(e) => setVersion(e.target.value)} size={8} />
            </label>
            <button type="button" disabled={busy || !yaml.trim()} onClick={() => void save()}>
              Save draft
            </button>
            <button
              type="button"
              className="primary"
              disabled={busy || !yaml.trim()}
              onClick={() => void publish()}
            >
              Publish
            </button>
          </div>

          <textarea
            className="admin-yaml"
            spellCheck={false}
            value={yaml}
            onChange={(e) => setYaml(e.target.value)}
            placeholder="Paste a lab.yaml here, or upload a file."
          />

          {message && <p className="admin-message" role="status">{message}</p>}
          {error && <p className="admin-error" role="alert">{error}</p>}
          {problems.length > 0 && (
            <ul className="admin-problems" aria-label="Validation problems">
              {problems.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="admin-users" aria-label="Users">
        <h2>Users ({users.length})</h2>
        <p className="admin-users-sub">
          Reset a forgotten student password here — the student signs in with the new password right away.
        </p>
        {users.length === 0 && <p className="admin-empty">No users yet.</p>}
        {users.map((u) => (
          <div key={u.id} className="admin-user-row">
            <span className="admin-user-email">
              {u.email} <span className="chip">{u.role}</span>
            </span>
            <span className="admin-user-reset">
              <input
                type="password"
                aria-label={`New password for ${u.email}`}
                placeholder="New password"
                value={resetPw[u.email] ?? ''}
                onChange={(e) => setResetPw((p) => ({ ...p, [u.email]: e.target.value }))}
              />
              <button type="button" onClick={() => void resetPassword(u.email)}>
                Reset password
              </button>
            </span>
          </div>
        ))}
        {userMessage && (
          <p className="admin-message" role="status">
            {userMessage}
          </p>
        )}
      </section>
    </div>
  );
}