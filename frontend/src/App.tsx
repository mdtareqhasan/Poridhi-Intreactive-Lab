import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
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

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          {/* Public landing page; the app itself lives under /app. */}
          <Route path="/" element={<HomePage />} />
          <Route path="/home" element={<Navigate to="/" replace />} />
          <Route path="/login" element={<LoginCard onDone={() => { window.location.href = '/app/lab-groups'; }} />} />
          <Route element={<AppShell />}>
            <Route path="/app/lab-groups" element={<LabGroupsPage />} />
            <Route path="/app/lab-groups/:group/:module" element={<ModulePage />} />
            <Route path="/app/labs/:labId" element={<LabDetailsPage />} />
            <Route path="/app/progress" element={<div className="page">Progress dashboard is post-MVP.</div>} />
            <Route path="/app/leaderboard" element={<div className="page">Leaderboard is post-MVP.</div>} />
          </Route>
          <Route
            path="/admin"
            element={
              <AuthGate>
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
          {/* The spec renderer is public: previewing a lab never needs a session or an account (§0B.2). */}
          <Route path="/preview/:labId" element={<PreviewPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}

function NotFound() {
  return (
    <div className="dot-grid" style={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', color: 'var(--c-ink-3)' }}>
      404 — this route does not exist.
    </div>
  );
}
