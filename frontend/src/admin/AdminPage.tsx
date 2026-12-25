import { useEffect, useMemo, useState, type ChangeEvent } from 'react';
import { api, ApiError } from '../api/client';
import type {
  AdminAsset,
  AdminImportResult,
  AdminLabDetail,
  AdminLabDoc,
  AdminModule,
  AdminSaveResult,
} from '../api/types';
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
  const [editOrder, setEditOrder] = useState('');
  const [labAssets, setLabAssets] = useState<AdminAsset[]>([]);
  const [moduleRows, setModuleRows] = useState<AdminModule[]>([]);
  const [newModuleTitle, setNewModuleTitle] = useState('');
  const [newModuleCategory, setNewModuleCategory] = useState('linux');
  const [newModuleOrder, setNewModuleOrder] = useState('');
  const [profiles, setProfiles] = useState<Array<{ id: string; label: string }>>([
    { id: 'linux-basic', label: 'ubuntu 22.04 · linux-basic' },
    { id: 'docker-basic', label: 'docker-in-docker · docker-basic' },
  ]);

  // --- Markdown import (document + images/diagrams folder) ---
  const [mdFile, setMdFile] = useState<{ file: File; relName: string } | null>(null);
  const [mdAssets, setMdAssets] = useState<Array<{ file: File; relName: string }>>([]);
  const [impLabId, setImpLabId] = useState('');
  const [impCategory, setImpCategory] = useState('linux');
  const [impCategoryNew, setImpCategoryNew] = useState('');
  const [impModule, setImpModule] = useState('__new__');
  const [impModuleNew, setImpModuleNew] = useState('');
  const [impProfile, setImpProfile] = useState('linux-basic');
  const [impLevel, setImpLevel] = useState('');
  const [impDuration, setImpDuration] = useState('');
  const [impOrder, setImpOrder] = useState('');
  const [impTitle, setImpTitle] = useState('');
  const [impBusy, setImpBusy] = useState(false);
  const [impWarnings, setImpWarnings] = useState<string[]>([]);

  const categories = useMemo(() => {
    const found = [...new Set(docs.map((d) => d.category).filter(Boolean))];
    return found.length ? found : ['linux', 'docker', 'aws', 'kubernetes'];
  }, [docs]);
  const modules = useMemo(() => {
    const fromDocs = docs.map((d) => d.module).filter(Boolean);
    const fromRegistry = moduleRows.map((m) => m.id);
    return [...new Set([...fromRegistry, ...fromDocs])].sort();
  }, [docs, moduleRows]);

  async function refresh() {
    try {
      const res = await api.get<{ labs: AdminLabDoc[] }>('/admin/labs');
      setDocs(res.labs);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 403 ? 'Author or admin role required.' : (e as Error).message);
    }
    try {
      const res = await api.get<{ modules: AdminModule[] }>('/admin/modules');
      setModuleRows(res.modules);
    } catch {
      setModuleRows([]);
    }
    try {
      const res = await api.get<{ users: Array<{ id: string; email: string; role: string }> }>('/auth/admin/users');
      setUsers(res.users);
    } catch {
      setUsers([]);
    }
    try {
      const res = await api.get<{ profiles: Array<{ id: string; label: string }> }>('/admin/profiles');
      if (res.profiles.length) setProfiles(res.profiles);
    } catch {
      /* keep the built-in fallback list */
    }
  }

  async function refreshAssets(id: string | null) {
    if (!id) {
      setLabAssets([]);
      return;
    }
    try {
      const res = await api.get<{ assets: AdminAsset[] }>(`/admin/labs/${id}/assets`);
      setLabAssets(res.assets);
    } catch {
      setLabAssets([]);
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
      setEditOrder(detail.order === undefined ? '' : String(detail.order));
      setProblems([]);
      void refreshAssets(id);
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

  function relName(file: File): string {
    return (file as File & { webkitRelativePath?: string }).webkitRelativePath || file.name;
  }

  function onMdFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setMdFile({ file, relName: file.name });
    const stem = file.name.replace(/\.[^.]+$/, '');
    if (!impLabId && stem.toLowerCase() !== 'readme') setImpLabId(stem);
    setMessage(`Selected document ${file.name}`);
  }

  function onFolder(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    if (!files.length) return;
    const mds = files.filter((f) => /\.(md|markdown)$/i.test(f.name));
    const md =
      mds.find((f) => /readme/i.test(f.name)) ??
      mds.sort((a, b) => relName(a).length - relName(b).length)[0];
    if (!md) {
      setError('That folder has no .md file — pick the lab document first.');
      return;
    }
    setMdFile({ file: md, relName: relName(md) });
    setMdAssets(files.filter((f) => f !== md).map((f) => ({ file: f, relName: relName(f) })));
    const stem = md.name.replace(/\.[^.]+$/, '');
    if (!impLabId && stem.toLowerCase() !== 'readme') setImpLabId(stem);
    setMessage(`Folder loaded: ${md.name} + ${files.length - 1} image/diagram file(s)`);
  }

  function onMdAssets(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    setMdAssets((prev) => {
      const merged = [...prev];
      for (const f of files) {
        if (!merged.some((a) => a.relName === relName(f))) merged.push({ file: f, relName: relName(f) });
      }
      return merged;
    });
  }

  async function submitImport() {
    if (!mdFile) {
      setError('Choose a .md document (or a folder containing one) first.');
      return;
    }
    const category = (impCategory === '__new__' ? impCategoryNew.trim() : impCategory).trim();
    const moduleName = (impModule === '__new__' ? impModuleNew.trim() : impModule).trim();
    if (!category) {
      setError('Category is required — pick one or type a new category.');
      return;
    }
    if (impModule === '__new__' && !moduleName) {
      setError('New module name is required — type it, or pick an existing module.');
      return;
    }
    const wantedId = impLabId.trim().toLowerCase();
    if (wantedId && docs.some((d) => d.id === wantedId)) {
      if (!window.confirm(`A lab "${wantedId}" already exists. Re-importing replaces its draft — continue?`)) return;
    }
    setImpBusy(true);
    setError(null);
    setMessage(null);
    setImpWarnings([]);
    setProblems([]);
    try {
      const fd = new FormData();
      fd.append('file', mdFile.file, mdFile.relName);
      for (const asset of mdAssets) fd.append('images', asset.file, asset.relName);
      if (impLabId.trim()) fd.append('labId', impLabId.trim());
      fd.append('category', category);
      if (moduleName) fd.append('module', moduleName);
      fd.append('profile', impProfile);
      if (impLevel) fd.append('level', impLevel);
      if (impDuration) fd.append('durationMin', impDuration);
      if (impOrder !== '') fd.append('order', impOrder);
      if (impTitle.trim()) fd.append('title', impTitle.trim());
      const res = await api.postForm<AdminImportResult>('/admin/labs/import-markdown', fd);
      setImpWarnings(res.warnings);
      setProblems(res.problems);
      setMessage(
        `Imported "${res.title}" (${res.id}) as a draft — ${res.steps} step(s), ${res.assets.length} image(s). Review the YAML below, then Publish.`,
      );
      setMdFile(null);
      setMdAssets([]);
      await refresh();
      await open(res.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Markdown import failed');
    } finally {
      setImpBusy(false);
    }
  }

  async function attachAssets(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    if (!selected || !files.length) return;
    const fd = new FormData();
    for (const f of files) fd.append('files', f, relName(f));
    try {
      const res = await api.postForm<{ assets: string[]; warnings: string[] }>(`/admin/labs/${selected}/assets`, fd);
      setMessage(`Attached ${res.assets.length} image(s) to ${selected}`);
      if (res.warnings.length) setError(res.warnings.join('; '));
      await refreshAssets(selected);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'image upload failed');
    }
    event.target.value = '';
  }

  async function removeAsset(filename: string) {
    if (!selected) return;
    try {
      await api.delete(`/admin/labs/${selected}/assets/${encodeURIComponent(filename)}`);
      await refreshAssets(selected);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'could not delete that image');
    }
  }

  async function createModule() {
    const title = newModuleTitle.trim();
    if (!title) {
      setError('Module name is required.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const order = newModuleOrder.trim() === '' ? null : Number(newModuleOrder);
      const row = await api.post<AdminModule>('/admin/modules', {
        name: title,
        title,
        category: newModuleCategory.trim() || 'linux',
        order,
      });
      setMessage(`Module "${row.title}" is ready — upload a .md lab into it, or it already has a card on the grid.`);
      setNewModuleTitle('');
      setNewModuleOrder('');
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'could not create that module');
    } finally {
      setBusy(false);
    }
  }

  async function saveModuleOrder(id: string, order: number) {
    if (!Number.isFinite(order) || order < 0) return;
    try {
      await api.put(`/admin/modules/${id}/order`, { order });
      setMessage(`Module ${id} moved to position ${order}`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'could not move that module');
    }
  }

  async function removeModule(id: string, labs: number) {
    const warn =
      labs > 0
        ? `Remove module "${id}" from the registry? ${labs} lab(s) still use it and stay in the catalogue.`
        : `Remove module "${id}"?`;
    if (!window.confirm(warn)) return;
    try {
      await api.delete(`/admin/modules/${id}`);
      setMessage(`Module ${id} removed`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'could not remove that module');
    }
  }

  async function moveLab(id: string, order: number) {
    if (!Number.isFinite(order) || order < 0) return;
    try {
      await api.put(`/admin/labs/${id}/order`, { order });
      setMessage(`${id} moved to position ${order}`);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'could not move that lab');
    }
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
      const order = editOrder.trim() === '' ? null : Number(editOrder);
      const res = await api.put<AdminSaveResult>(`/admin/labs/${id}`, { yaml, order });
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
        setLabAssets([]);
        setEditOrder('');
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
        <p>Documents are stored in the database. Import a Markdown lab with its images, review the generated spec, then publish a version.</p>
      </header>

      <section className="admin-import" aria-label="Import Markdown lab">
        <h2>Upload a Markdown lab</h2>
        <p className="admin-import-sub">
          Pick a <strong>.md</strong> document, or a whole folder containing the .md plus its{' '}
          <strong>images / diagrams</strong> folder. Every <code>##</code> heading becomes a step, code fences and
          images keep their place, and images are stored with the lab so they render dynamically.
        </p>
        <div className="admin-import-files">
          <label className="admin-file">
            .md document
            <input type="file" accept=".md,.markdown,text/markdown" onChange={onMdFile} />
          </label>
          <label className="admin-file">
            Lab folder (.md + images)
            <input
              type="file"
              multiple
              {...({ webkitdirectory: '' } as Record<string, string>)}
              onChange={onFolder}
            />
          </label>
          <label className="admin-file">
            Add images / diagrams
            <input type="file" multiple accept="image/*,.svg" onChange={onMdAssets} />
          </label>
        </div>
        {mdFile && (
          <p className="admin-import-chosen">
            Document: <strong>{mdFile.relName}</strong>
            {mdAssets.length > 0 && <> · {mdAssets.length} image file(s): {mdAssets.map((a) => a.relName).join(', ')}</>}
          </p>
        )}
        <div className="admin-import-fields">
          <label className="admin-field">
            Lab ID <span className="micro">(blank = from file/title)</span>
            <input value={impLabId} onChange={(e) => setImpLabId(e.target.value)} placeholder="my-networking-lab" />
          </label>
          <label className="admin-field">
            Title override <span className="micro">(optional)</span>
            <input value={impTitle} onChange={(e) => setImpTitle(e.target.value)} placeholder="From # heading in the .md" />
          </label>
          <label className="admin-field">
            Category
            <select value={impCategory} onChange={(e) => setImpCategory(e.target.value)}>
              {categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
              <option value="__new__">+ New category…</option>
            </select>
          </label>
          {impCategory === '__new__' && (
            <label className="admin-field">
              New category name
              <input value={impCategoryNew} onChange={(e) => setImpCategoryNew(e.target.value)} placeholder="e.g. Networking" />
            </label>
          )}
          <label className="admin-field">
            Module
            <select value={impModule} onChange={(e) => setImpModule(e.target.value)}>
              {modules.map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
              <option value="__new__">+ New module…</option>
            </select>
          </label>
          {impModule === '__new__' && (
            <label className="admin-field">
              New module name
              <input value={impModuleNew} onChange={(e) => setImpModuleNew(e.target.value)} placeholder="e.g. Linux Networking Basics" />
            </label>
          )}
          <label className="admin-field">
            Environment profile
            <select value={impProfile} onChange={(e) => setImpProfile(e.target.value)}>
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>{p.label}</option>
              ))}
            </select>
          </label>
          <label className="admin-field">
            Level
            <select value={impLevel} onChange={(e) => setImpLevel(e.target.value)}>
              <option value="">From document</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <label className="admin-field">
            Duration (minutes)
            <input type="number" min={5} max={480} value={impDuration} onChange={(e) => setImpDuration(e.target.value)} placeholder="From document" />
          </label>
          <label className="admin-field">
            Order <span className="micro">(position in catalogue; blank = 0)</span>
            <input type="number" min={0} value={impOrder} onChange={(e) => setImpOrder(e.target.value)} placeholder="e.g. 30" />
          </label>
        </div>
        <div className="admin-import-actions">
          <button type="button" className="primary" disabled={impBusy || !mdFile} onClick={() => void submitImport()}>
            {impBusy ? 'Importing…' : 'Import Markdown lab'}
          </button>
          <span className="micro">
            Creates a draft — review the generated spec, fix any warnings, then Publish from the editor.
          </span>
        </div>
        {impWarnings.length > 0 && (
          <ul className="admin-problems" aria-label="Import warnings">
            {impWarnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        )}
      </section>

      <section className="admin-modules" aria-label="Modules">
        <h2>Modules ({moduleRows.length})</h2>
        <p className="admin-users-sub">
          A module is a card on the lab-groups page. Open a new one here, then upload its .md labs, or reorder the
          cards by typing a position and pressing Move.
        </p>
        <div className="admin-module-new">
          <label className="admin-field">
            New module name
            <input
              value={newModuleTitle}
              onChange={(e) => setNewModuleTitle(e.target.value)}
              placeholder="e.g. Linux Networking Basics"
            />
          </label>
          <label className="admin-field">
            Category
            <input
              value={newModuleCategory}
              onChange={(e) => setNewModuleCategory(e.target.value)}
              placeholder="linux"
            />
          </label>
          <label className="admin-field">
            Order
            <input
              type="number"
              min={0}
              value={newModuleOrder}
              onChange={(e) => setNewModuleOrder(e.target.value)}
              placeholder="0"
            />
          </label>
          <button type="button" className="primary" disabled={busy} onClick={() => void createModule()}>
            Open module
          </button>
        </div>
        {moduleRows.length === 0 && <p className="admin-empty">No modules registered yet.</p>}
        {moduleRows.map((m) => (
          <div key={m.id} className="admin-module-row">
            <span className="admin-module-name">
              <strong>{m.title}</strong> <span className="micro">({m.id}) · {m.category || 'no category'} · {m.labs} lab(s)</span>
            </span>
            <span className="admin-user-reset">
              <input
                type="number"
                min={0}
                defaultValue={m.order}
                aria-label={`Order for ${m.title}`}
                onBlur={(e) => {
                  const next = Number(e.target.value);
                  if (Number.isFinite(next) && next !== m.order) void saveModuleOrder(m.id, next);
                }}
              />
              <button type="button" onClick={() => void removeModule(m.id, m.labs)}>
                Remove
              </button>
            </span>
          </div>
        ))}
      </section>

      <div className="admin-grid">
        <aside className="admin-list">
          <h2>Stored labs ({docs.length})</h2>
          {docs.map((doc) => (
            <div key={doc.id} className={`admin-row${selected === doc.id ? ' active' : ''}`}>
              <button type="button" className="admin-open" onClick={() => void open(doc.id)}>
                <strong>{doc.title || doc.id}</strong>
                <span>
                  {doc.category} / {doc.module} · #{doc.order ?? 0} · {doc.status}
                  {doc.latestVersion ? ` · v${doc.latestVersion}` : ''}
                </span>
              </button>
              <span className="admin-row-order">
                <input
                  type="number"
                  min={0}
                  defaultValue={doc.order ?? 0}
                  aria-label={`Position of ${doc.id}`}
                  onBlur={(e) => {
                    const next = Number(e.target.value);
                    if (Number.isFinite(next) && next !== (doc.order ?? 0)) void moveLab(doc.id, next);
                  }}
                />
              </span>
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
            <label className="admin-version">
              Order
              <input
                type="number"
                min={0}
                value={editOrder}
                onChange={(e) => setEditOrder(e.target.value)}
                size={6}
                aria-label="Catalogue order for this lab"
                placeholder="0"
              />
            </label>
            <label className="admin-file">
              Attach images
              <input type="file" multiple accept="image/*,.svg" disabled={!selected} onChange={attachAssets} />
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

          {selected && (
            <div className="admin-assets" aria-label="Uploaded images for this lab">
              <span className="micro">Images:</span>
              {labAssets.length === 0 && <span className="micro">none attached</span>}
              {labAssets.map((a) => (
                <span key={a.filename} className="admin-asset-chip">
                  <a href={a.url} target="_blank" rel="noreferrer">{a.filename}</a>
                  <button
                    type="button"
                    aria-label={`Delete ${a.filename}`}
                    onClick={() => void removeAsset(a.filename)}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          )}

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