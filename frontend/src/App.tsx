import { BrowserRouter, Link, Navigate, Route, Routes, useParams } from 'react-router-dom';
import { ThemeProvider } from './theme/ThemeProvider';
import { AppShell } from './components/AppShell';
import { LabGroupsPage } from './grid/LabGroupsPage';
import { ModulePage } from './grid/ModulePage';
import { LabDetailsPage } from './grid/LabDetailsPage';
import { LabWorkspace } from './workspace/LabWorkspace';
import { PreviewPage } from './preview/PreviewPage';
import { ReportPage } from './report/ReportPage';
import { AdminPage } from './admin/AdminPage';
import { AuthGate, LoginCard } from './components/LoginCard';
import { HomePage } from './home/HomePage';
import { ProgressPage } from './progress/ProgressPage';
import { LeaderboardPage } from './progress/LeaderboardPage';

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          {/* Public landing page; the app itself lives under /app. */}
          <Route path="/" element={<HomePage />} />
          <Route path="/home" element={<Navigate to="/" replace />} />
          <Route path="/login" element={<LoginCard onDone={() => { window.location.href = '/app/lab-groups'; }} />} />
          {/* Legacy module slugs (pre-restructure bookmarks) -> current modules */}
          <Route path="/app" element={<Navigate to="/app/lab-groups" replace />} />
          <Route
            path="/app/lab-groups/puku-lab-test/docker"
            element={<Navigate to="/app/lab-groups/puku-lab-test/basic-docker-concepts?state=grid" replace />}
          />
          <Route
            path="/app/lab-groups/puku-lab-test/linux-basics"
            element={<Navigate to="/app/lab-groups/puku-lab-test/linux?state=grid" replace />}
          />
          <Route path="/labs/:labId" element={<LegacyLabRedirect />} />
          {/* Everything under /app needs an account: no labs, no spec, no terminal
              without a signed-in session (the API enforces this too, 401). */}
          <Route
            element={
              <AuthGate>
                <AppShell />
              </AuthGate>
            }
          >
            <Route path="/app/lab-groups" element={<LabGroupsPage />} />
            <Route path="/app/lab-groups/:group/:module" element={<ModulePage />} />
            <Route path="/app/labs/:labId" element={<LabDetailsPage />} />
            <Route path="/app/progress" element={<ProgressPage />} />
            <Route path="/app/leaderboard" element={<LeaderboardPage />} />
          </Route>
          <Route
            path="/admin"
            element={
              <AuthGate role="admin">
                <AdminPage />
              </AuthGate>
            }
          />
          <Route
            path="/lab/:labId"
            element={
              <AuthGate>
                <LabWorkspace />
              </AuthGate>
            }
          />
          <Route
            path="/lab/:labId/report"
            element={
              <AuthGate>
                <ReportPage />
              </AuthGate>
            }
          />
          {/* Preview renders a lab guide, so it is behind the same sign-in as the lab. */}
          <Route
            path="/preview/:labId"
            element={
              <AuthGate>
                <PreviewPage />
              </AuthGate>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}

function LegacyLabRedirect() {
  const { labId = '' } = useParams();
  return <Navigate to={`/app/labs/${labId}`} replace />;
}

function NotFound() {
  return (
    <div className="dot-grid" style={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', color: 'var(--c-ink-3)' }}>
      <div style={{ textAlign: 'center' }}>
        <p>404 — this route does not exist.</p>
        <p style={{ display: 'flex', gap: 10, justifyContent: 'center', marginTop: 14 }}>
          <Link className="btn btn-primary" to="/">
            Home
          </Link>
          <Link className="btn" to="/app/lab-groups">
            Lab groups
          </Link>
        </p>
      </div>
    </div>
  );
}
