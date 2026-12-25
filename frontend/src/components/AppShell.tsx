import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { Icon } from './Icon';
import { AuthGate } from './LoginCard';
import { useTheme } from '../theme/ThemeProvider';
import { api } from '../api/client';
import './AppShell.css';

const NAV = [
  { to: '/', label: 'Home', icon: 'home', end: true },
  { to: '/app/lab-groups', label: 'Lab groups', icon: 'grid', end: true },
  { to: '/app/progress', label: 'Progress', icon: 'progress', end: false },
  { to: '/app/leaderboard', label: 'Leaderboard', icon: 'trophy', end: false },
];

/** 56px sticky app header (§2.4). Running-lab pill data comes from the API, never hardcoded. */
export function AppShell() {
  const { theme, toggle } = useTheme();
  const [me, setMe] = useState<{ email: string; role: string } | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const role = me?.role ?? null;
  const location = useLocation();

  useEffect(() => {
    api
      .get<{ email: string; role: string }>('/auth/me')
      .then(setMe)
      .catch(() => setMe(null));
  }, []);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  const initials = (me?.email ?? 'SA')
    .replace(/[^a-z0-9]/gi, '')
    .slice(0, 2)
    .toUpperCase();

  async function signOut() {
    try {
      await api.post('/auth/logout', {});
    } catch {
      /* cookie may already be gone — still leave the app */
    }
    window.location.href = '/login';
  }

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <div className="app-window">
        <header className="app-header">
          <NavLink to="/" className="brand" aria-label="Puku home">
            <img className="brand-mark brand-logo-img" src="/logos/puku.svg" alt="" width={17} height={21} />
            <span className="brand-word">
              Puku <span className="brand-word-dim">Labs</span>
            </span>
          </NavLink>

          <nav className="app-nav" aria-label="Primary">
            {NAV.map((item) => (
              <NavLink
                key={item.label}
                to={item.to}
                end={item.end}
                className={({ isActive }) => (isActive ? 'active' : undefined)}
              >
                <Icon name={item.icon} size={15} />
                {item.label}
              </NavLink>
            ))}
            {role && (role === 'admin' || role === 'author') && (
              <NavLink
                to="/admin"
                className={({ isActive }) => (isActive ? 'active' : undefined)}
              >
                <Icon name="grid" size={15} />
                Admin
              </NavLink>
            )}
          </nav>

          <div className="header-right">
            <button className="icon-btn" aria-label="Search labs">
              <Icon name="search" size={16} />
            </button>
            <span className="meter" title="Daily streak">
              <Icon name="flame" size={15} className="flame" />
              3
            </span>
            <span className="meter" title="XP">
              <Icon name="circle" size={14} />
              1,240
            </span>
            <button
              className="icon-btn"
              onClick={toggle}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            >
              <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={16} />
            </button>
            <button className="icon-btn" aria-label="Notifications">
              <Icon name="bell" size={16} />
              <span className="badge-count">2</span>
            </button>
            <div className="profile-wrap">
              <button
                type="button"
                className="avatar-btn"
                aria-haspopup="menu"
                aria-expanded={menuOpen}
                aria-label="Profile menu"
                title={me ? `Signed in as ${me.email}` : 'Profile'}
                onClick={() => setMenuOpen((o) => !o)}
              >
                <span className="avatar" aria-hidden="true">
                  {initials}
                </span>
              </button>
              {menuOpen && (
                <>
                  <button
                    type="button"
                    className="profile-backdrop"
                    aria-label="Close profile menu"
                    onClick={() => setMenuOpen(false)}
                  />
                  <div className="profile-menu" role="menu">
                    <div className="profile-menu-head">
                      <span className="profile-email">{me?.email ?? 'Signed in'}</span>
                      {role && <span className="chip profile-role">{role}</span>}
                    </div>
                    <Link role="menuitem" to="/app/progress" onClick={() => setMenuOpen(false)}>
                      <Icon name="progress" size={15} /> My progress
                    </Link>
                    <Link role="menuitem" to="/app/leaderboard" onClick={() => setMenuOpen(false)}>
                      <Icon name="trophy" size={15} /> Leaderboard
                    </Link>
                    {(role === 'admin' || role === 'author') && (
                      <Link role="menuitem" to="/admin" onClick={() => setMenuOpen(false)}>
                        <Icon name="grid" size={15} /> Admin panel
                      </Link>
                    )}
                    <div className="profile-menu-sep" />
                    <button type="button" role="menuitem" className="profile-signout" onClick={() => void signOut()}>
                      <Icon name="power" size={15} /> Sign out
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </header>

        <main className="app-main" id="main">
          <AuthGate>
            <Outlet />
          </AuthGate>
        </main>
      </div>
    </div>
  );
}
