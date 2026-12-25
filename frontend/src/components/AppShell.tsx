import { useEffect, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { Icon } from './Icon';
import { AuthGate } from './LoginCard';
import { useTheme } from '../theme/ThemeProvider';
import { api } from '../api/client';
import './AppShell.css';

const NAV = [
  { to: '/app/lab-groups', label: 'Home', icon: 'home', end: false },
  { to: '/app/lab-groups', label: 'Lab groups', icon: 'grid', end: true },
  { to: '/app/progress', label: 'Progress', icon: 'progress', end: false },
  { to: '/app/leaderboard', label: 'Leaderboard', icon: 'trophy', end: false },
];

/** 56px sticky app header (§2.4). Running-lab pill data comes from the API, never hardcoded. */
export function AppShell() {
  const { theme, toggle } = useTheme();
  const [role, setRole] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ role: string }>('/auth/me')
      .then((me) => setRole(me.role))
      .catch(() => setRole(null));
  }, []);

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <div className="app-window">
        <header className="app-header">
          <NavLink to="/app/lab-groups" className="brand" aria-label="Puku home">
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
            <span className="avatar" title="Signed in">
              SA
            </span>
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
