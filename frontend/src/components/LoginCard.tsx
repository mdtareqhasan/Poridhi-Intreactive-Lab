import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { api } from '../api/client';

/** Demo-auth gate (§6.3): every route that needs the API goes through here.
 *  Unauthenticated visitors get a login/register card instead of a blank error. */
export function AuthGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<'loading' | 'in' | 'out'>('loading');

  useEffect(() => {
    let live = true;
    api
      .get('/auth/me')
      .then(() => live && setState('in'))
      .catch(() => live && setState('out'));
    return () => {
      live = false;
    };
  }, []);

  if (state === 'loading') {
    return (
      <div className="page" style={{ padding: 24 }}>
        <div className="empty-state dot-grid">Loading…</div>
      </div>
    );
  }
  if (state === 'out') return <LoginCard onDone={() => setState('in')} />;
  return <>{children}</>;
}

export function LoginCard({ onDone }: { onDone: () => void }) {
  const [email, setEmail] = useState('demo@puku.local');
  const [password, setPassword] = useState('demo12345');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent, mode: 'login' | 'register') {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post(mode === 'login' ? '/auth/login' : '/auth/register', { email, password });
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'authentication failed');
    } finally {
      setBusy(false);
    }
  }

  const field: React.CSSProperties = {
    width: '100%',
    height: 34,
    padding: '0 10px',
    borderRadius: 4,
    border: '1px solid var(--c-line-strong)',
    background: 'var(--c-card)',
    color: 'var(--c-ink)',
    fontSize: 13,
  };

  return (
    <div style={{ display: 'grid', placeItems: 'center', minHeight: '60dvh', padding: 24 }}>
      <form
        onSubmit={(e) => void submit(e, 'login')}
        style={{
          width: 340,
          maxWidth: '100%',
          border: '1px solid var(--c-line)',
          borderRadius: 2,
          background: 'var(--c-card)',
          padding: 24,
          display: 'grid',
          gap: 12,
        }}
      >
        <h2 style={{ margin: 0, fontSize: 18, display: 'flex', alignItems: 'center', gap: 9 }}>
          <img src="/logos/puku.svg" alt="" width={16} height={20} />
          Sign in to Puku Labs
        </h2>
        <p style={{ margin: 0, color: 'var(--c-ink-3)', fontSize: 13 }}>
          Demo auth (§6.3) — use the demo account prefilled below, or register your own.
        </p>
        <label style={{ display: 'grid', gap: 6, fontSize: 12, color: 'var(--c-ink-2)' }}>
          Email
          <input style={field} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label style={{ display: 'grid', gap: 6, fontSize: 12, color: 'var(--c-ink-2)' }}>
          Password
          <input
            style={field}
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && (
          <p role="alert" style={{ margin: 0, color: 'var(--c-danger)', fontSize: 13 }}>
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={busy}
          style={{
            height: 34,
            borderRadius: 4,
            border: '1px solid var(--c-line-strong)',
            background: 'var(--c-accent)',
            color: 'var(--c-on-accent)',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={(e) => void submit(e as unknown as FormEvent, 'register')}
          style={{
            height: 34,
            borderRadius: 4,
            border: '1px solid var(--c-line)',
            background: 'var(--c-card)',
            color: 'var(--c-ink)',
            cursor: 'pointer',
          }}
        >
          Register new account
        </button>
      </form>
    </div>
  );
}
