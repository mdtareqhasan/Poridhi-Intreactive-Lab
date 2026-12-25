import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { api } from '../api/client';
import './LoginCard.css';

/** The two doors of the sign-in card. `admin` also gets the content panel. */
export type SignInRole = 'student' | 'admin';

interface RoleCopy {
  label: string;
  blurb: string;
  email: string;
  password: string;
  submit: string;
}

/** Demo credentials are prefilled so signing in is one click per role. */
const ROLE_COPY: Record<SignInRole, RoleCopy> = {
  student: {
    label: 'Student',
    blurb: 'Open labs, run the terminal and track progress.',
    email: 'lab123@gmail.com',
    password: 'lab123',
    submit: 'Sign in as student',
  },
  admin: {
    label: 'Admin',
    blurb: 'Full access — every lab plus the content panel for uploads.',
    email: 'admin123@gmail.com',
    password: 'admin123',
    submit: 'Sign in as admin',
  },
};

/** Demo-auth gate (§6.3): every route that needs the API goes through here.
 *  Unauthenticated visitors get a login/register card instead of a blank error. */
export function AuthGate({
  children,
  role = null,
}: {
  children: ReactNode;
  /** Require an admin/author account; a student sees the admin door instead. */
  role?: SignInRole | 'any' | null;
}) {
  const [state, setState] = useState<'loading' | 'in' | 'out'>('loading');
  const [who, setWho] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let live = true;
    setState('loading');
    api
      .get<{ role?: string }>('/auth/me')
      .then((me) => {
        if (!live) return;
        setWho(me.role ?? null);
        setState('in');
      })
      .catch(() => live && setState('out'));
    return () => {
      live = false;
    };
  }, [reloadKey]);

  if (state === 'loading') {
    return (
      <div className="page" style={{ padding: 24 }}>
        <div className="empty-state dot-grid">Loading…</div>
      </div>
    );
  }
  if (state === 'out') {
    // An admin-only route sends the visitor straight to the admin door.
    const initial = role === 'admin' ? 'admin' : 'student';
    // Come back to the page they asked for, not to the generic landing route.
    const here =
      typeof window !== 'undefined' ? window.location.pathname + window.location.search : '/app/lab-groups';
    return (
      <LoginCard
        initialRole={initial}
        onDone={() => {
          if (role === 'admin') setReloadKey((k) => k + 1);
          else if (here.startsWith('/app') || here.startsWith('/lab') || here.startsWith('/preview') || here === '/admin') {
            setState('in');
          } else {
            window.location.href = '/app/lab-groups';
          }
        }}
      />
    );
  }
  if (role === 'admin' && who !== 'admin' && who !== 'author') {
    return (
      <LoginCard
        initialRole="admin"
        // Re-run the /auth/me probe so the gate sees the new role.
        onDone={() => setReloadKey((k) => k + 1)}
      />
    );
  }
  return <>{children}</>;
}

export function LoginCard({
  onDone,
  initialRole = 'student',
}: {
  onDone: () => void;
  initialRole?: SignInRole;
}) {
  const [role, setRole] = useState<SignInRole>(initialRole);
  const copy = ROLE_COPY[role];
  const [email, setEmail] = useState(ROLE_COPY[initialRole].email);
  const [password, setPassword] = useState(ROLE_COPY[initialRole].password);
  const [error, setError] = useState<string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function pickRole(next: SignInRole) {
    setRole(next);
    setError(null);
    setHint(null);
    // Switching doors swaps in that role's demo account; typing over it still works.
    setEmail(ROLE_COPY[next].email);
    setPassword(ROLE_COPY[next].password);
  }

  async function submit(event: FormEvent, mode: 'login' | 'register') {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api.post<{ role?: string }>(
        mode === 'login' ? '/auth/login' : '/auth/register',
        { email, password },
      );
      if (mode === 'login' && role === 'admin' && res.role !== 'admin' && res.role !== 'author') {
        // Don't leave a student session cookie behind a failed admin sign-in.
        try {
          await api.post('/auth/logout', {});
        } catch {
          /* already signed out */
        }
        setError('This account is not an admin — use the Student tab instead.');
        return;
      }
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'authentication failed');
      if (mode === 'login') {
        setHint(
          role === 'admin'
            ? 'No admin signed in yet? Set ADMIN_EMAIL/ADMIN_PASSWORD (or DEMO_SEED_ACCOUNTS=1) in the server .env and restart the backend.'
            : 'First time here? Use Register new account below — then sign in with the same email and password.',
        );
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="signin-shell">
      <form className="signin-card" onSubmit={(e) => void submit(e, 'login')}>
        <h2 className="signin-title">
          <img src="/logos/puku.svg" alt="" width={16} height={20} />
          Sign in to Puku Labs
        </h2>

        <div className="signin-roles" role="tablist" aria-label="Account type">
          {(['student', 'admin'] as SignInRole[]).map((r) => (
            <button
              key={r}
              type="button"
              role="tab"
              aria-selected={role === r}
              className={`signin-role ${role === r ? 'active' : ''}`}
              onClick={() => pickRole(r)}
            >
              <span className="signin-role-label">{ROLE_COPY[r].label}</span>
              <span className="signin-role-blurb">{ROLE_COPY[r].blurb}</span>
            </button>
          ))}
        </div>

        <label className="signin-field">
          Email
          <input
            type="email"
            required
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="signin-field">
          Password
          <input
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>

        {error && (
          <p role="alert" className="signin-error">
            {error}
          </p>
        )}
        {hint && <p className="signin-hint">{hint}</p>}

        <button type="submit" className="btn btn-primary signin-submit" disabled={busy}>
          {busy ? 'Signing in…' : copy.submit}
        </button>

        {role === 'student' && (
          <button
            type="button"
            className="btn signin-register"
            disabled={busy}
            onClick={(e) => void submit(e as unknown as FormEvent, 'register')}
          >
            Register new account
          </button>
        )}
      </form>
    </div>
  );
}
