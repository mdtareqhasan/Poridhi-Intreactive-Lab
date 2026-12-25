import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import type { AiResponse, CheckResponse, LabSpec, SessionOut, SessionStep } from '../api/types';
import { GuidePane } from './GuidePane';
import { TerminalPane, type WsState } from '../terminal/TerminalPane';
import type { AiMode } from './AiPanel';
import { AiPanelHost, type AiPanelHandle } from './AiPanelHost';
import { TimerPill } from './TimerPill';
import { ToolRail, type PaneTool } from './ToolRail';
import { EditorPane } from './EditorPane';
import { Icon } from '../components/Icon';
import { useTheme } from '../theme/ThemeProvider';
import { terminalBridge } from '../state/terminalBridge';
import '../styles/guide.css';
import '../styles/workspace.css';

interface Toast {
  id: number;
  text: string;
  kind?: 'ok' | 'bad';
}

/** Lab workspace: header, tool rail, guide + terminal (+ docked AI panel on xl). §2.4 / S7b. */
export function LabWorkspace() {
  const { labId = '' } = useParams();
  const [search] = useSearchParams();
  const navigate = useNavigate();
  const { theme, setTheme } = useTheme();

  const [spec, setSpec] = useState<LabSpec | null>(null);
  const [session, setSession] = useState<SessionOut | null>(null);
  const [steps, setSteps] = useState<SessionStep[]>([]);
  const [activeStepId, setActiveStepId] = useState('');
  const [checks, setChecks] = useState<Record<string, CheckResponse>>({});
  const [passedSteps, setPassedSteps] = useState<Set<string>>(new Set());
  const [checkPending, setCheckPending] = useState<string | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [wsState, setWsState] = useState<WsState>('idle');
  const [showAi, setShowAi] = useState(true);
  const [mobilePane, setMobilePane] = useState<'guide' | 'terminal'>('guide');
  const [rightTab, setRightTab] = useState<'terminal' | 'editor'>('terminal');
  const [error, setError] = useState<string | null>(null);
  const [showGuide, setShowGuide] = useState(true);
  const toastId = useRef(0);
  const aiRef = useRef<AiPanelHandle>(null);

  const toast = useCallback((text: string, kind?: 'ok' | 'bad') => {
    // Dedupe identical toasts: a failing terminal must never spam the same message.
    setToasts((t) => {
      if (t.some((x) => x.text === text && x.kind === kind)) return t;
      const id = ++toastId.current;
      window.setTimeout(() => setToasts((cur) => cur.filter((x) => x.id !== id)), 3200);
      return [...t, { id, text, kind }];
    });
  }, []);

  // Stable identity: an inline arrow here would re-create TerminalPane's WS
  // effect on every workspace render and churn the connection.
  const handleTicketError = useCallback((message: string) => toast(message, 'bad'), [toast]);

  /** Spec + session bootstrap. Preview never reaches this component. */
  useEffect(() => {
    let cancelled = false;
    setError(null);
    api
      .get<LabSpec>(`/labs/${labId}/spec`)
      .then((s) => {
        if (cancelled) return;
        setSpec(s);
        setActiveStepId((cur) => cur || s.steps[0]?.id || '');
      })
      .catch((e: Error) => !cancelled && setError(e.message));
    return () => {
      cancelled = true;
    };
  }, [labId]);

  const refreshSession = useCallback(
    async (sessionId: string) => {
      const s = await api.get<SessionOut>(`/sessions/${sessionId}`);
      setSession(s);
      if (s.steps) setSteps(s.steps);
    },
    [],
  );

  // Activating a lab = POST /sessions (idempotent per lab+user: reuses a live session).
  useEffect(() => {
    let poll: number | null = null;
    let cancelled = false;

    if (!spec) return;
    api
      .post<SessionOut>('/sessions', { labId })
      .then(async (s) => {
        if (cancelled) return;
        setSession(s);
        if (s.state === 'provisioning' || s.state === 'requested') {
          poll = window.setInterval(() => {
            api
              .get<SessionOut>(`/sessions/${s.id}`)
              .then((next) => {
                setSession(next);
                if (next.steps) setSteps(next.steps);
                if (next.state !== 'provisioning' && next.state !== 'requested' && poll) {
                  window.clearInterval(poll);
                  poll = null;
                }
              })
              .catch(() => undefined);
          }, 1500);
        } else if (s.steps) {
          setSteps(s.steps);
        }
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      });

    return () => {
      cancelled = true;
      if (poll) window.clearInterval(poll);
    };
  }, [spec, labId]);

  const running = session?.state === 'running' || session?.state === 'reconnecting';

  useEffect(() => {
    terminalBridge.setRunning(Boolean(running));
  }, [running]);

  // "Activate Server": starts the lab's service inside the container (the Docker
  // daemon for the docker profile). The button lives in the terminal pane.
  const activateServer = useCallback(async (): Promise<string | null> => {
    if (!session) return 'No lab session yet — start the lab first.';
    try {
      const res = await api.post<{ ok: boolean; message?: string }>(
        `/sessions/${session.id}/activate-server`,
        {},
      );
      if (res.ok) {
        toast('Lab server activated — try your command now', 'ok');
        return null;
      }
      const message = res.message ?? 'The lab server did not start';
      toast(message, 'bad');
      return message;
    } catch (e) {
      const message = (e as Error).message;
      toast(message, 'bad');
      return message;
    }
  }, [session, toast]);

  const onVerify = useCallback(
    async (stepId: string) => {
      if (!session) return;
      setCheckPending(stepId);
      try {
        const res = await api.post<CheckResponse>(`/sessions/${session.id}/checks`, { stepId });
        setChecks((c) => ({ ...c, [stepId]: res }));
        await refreshSession(session.id);
        if (res.manual) {
          // Guide-only step: nothing to execute, nothing to fail. Do not open the AI
          // debug panel — there is no failing check to discuss.
          toast('This step has no machine checks — follow the guide and continue', 'ok');
          return;
        }
        if (res.passed) {
          setPassedSteps((p) => new Set(p).add(stepId));
          toast('All checks passed for this step', 'ok');
        } else {
          toast('Some checks failed — see evidence in the card', 'bad');
          setShowAi(true);
          aiRef.current?.openDebug(res);
        }
      } catch (e) {
        toast((e as Error).message, 'bad');
        if (e instanceof ApiError && e.status === 409) await refreshSession(session.id);
      } finally {
        setCheckPending(null);
      }
    },
    [session, refreshSession, toast],
  );

  const onQuiz = useCallback(
    async (blockId: string, choice: number) => {
      if (!session) return false;
      const res = await api.post<{ score: number; total: number; correct: boolean[] }>(
        `/sessions/${session.id}/quiz`,
        { blockId, answers: [choice] },
      );
      return res.correct[0] ?? false;
    },
    [session],
  );

  const onAsk = useCallback(
    async (mode: AiMode, message: string): Promise<AiResponse> => {
      if (!session) throw new Error('no active session');
      return api.post<AiResponse>(`/sessions/${session.id}/ai`, { mode, message, stepId: activeStepId });
    },
    [session, activeStepId],
  );

  const onEndSession = useCallback(async () => {
    if (!session) return;
    try {
      await api.post<SessionOut>(`/sessions/${session.id}/end`);
      sessionStorage.setItem('puku:last-session', session.id);
      toast('Session ended', 'ok');
      navigate(`/lab/${labId}/report`);
    } catch (e) {
      toast((e as Error).message, 'bad');
    }
  }, [session, labId, navigate, toast]);

  const stateParam = search.get('state');
  const displayState = stateParam ?? session?.state ?? 'ready';
  const machineLabel = session?.machine ?? '';
  const statusText = useMemo(() => {
    if (session?.state === 'provisioning' || session?.state === 'requested') return 'Environment starting…';
    if (session?.state === 'running') return `environment running${session.vmIp ? ` · ${session.vmIp}` : ''}`;
    if (session?.state === 'reconnecting' || wsState === 'reconnecting') return 'reconnecting…';
    if (session?.state === 'ended' || session?.state === 'expired') return 'session ended';
    if (session?.state === 'error') return 'environment error';
    return 'idle';
  }, [session, wsState]);

  if (error) {
    return (
      <div className="ws">
        <div className="ws-header">
          <Link className="btn btn-ghost" to="/app/lab-groups">
            <Icon name="arrowLeft" size={14} />
            Labs
          </Link>
        </div>
        <div className="page">
          <div className="empty-state dot-grid">{error}</div>
        </div>
      </div>
    );
  }

  if (!spec) {
    return (
      <div className="ws">
        <div className="page">
          <div className="empty-state dot-grid">Loading lab…</div>
        </div>
      </div>
    );
  }

  const paneTool: PaneTool = mobilePane === 'guide' ? 'guide' : 'terminal';

  return (
    <div className={`ws ${showAi ? 'with-ai' : ''}`}>
      <header className="ws-header">
        <Link className="btn btn-ghost" to={`/app/labs/${spec.lab.id}`} style={{ height: 26, padding: '0 6px' }}>
          <Icon name="arrowLeft" size={14} />
        </Link>
        <span className="ws-crumb">
          <span className="ctx">Puku Lab · {spec.lab.category} /</span>
          <span className="title">{spec.lab.title}</span>
        </span>
        <div className="ws-header-right">
          <TimerPill endsAt={session?.endsAt ?? null} startedAt={session?.createdAt ?? null} />
          <div className="theme-switch" role="radiogroup" aria-label="Theme">
            <button role="radio" aria-checked={theme === 'dark'} aria-label="Dark theme" onClick={() => setTheme('dark')}>
              <Icon name="moon" size={13} />
            </button>
            <button role="radio" aria-checked={theme === 'light'} aria-label="Light theme" onClick={() => setTheme('light')}>
              <Icon name="sun" size={13} />
            </button>
          </div>
        </div>
      </header>

      <div className="session-banner">
        <span className={`dot ${running ? 'dot-success dot-pulse' : session?.state === 'error' ? 'dot-danger' : 'dot-warning'}`} />
        <span className="mono" style={{ fontSize: 11 }}>
          {statusText}
        </span>
        {stateParam && <span className="chip">qa state: {stateParam}</span>}
        <span className="spacer" />
        {session && <span className="micro">session {session.id.slice(0, 12)}</span>}
      </div>

      <div className="ws-body">
        <ToolRail
          active={paneTool}
          onSelect={(tool) => setMobilePane(tool === 'guide' ? 'guide' : 'terminal')}
          onEndSession={() => void onEndSession()}
          onToggleGuide={() => setShowGuide((v) => !v)}
          showAi={showAi}
          onToggleAi={() => setShowAi((v) => !v)}
        />

        <div className="panes">
          <div className="mobile-switch">
            <button aria-pressed={mobilePane === 'guide'} onClick={() => setMobilePane('guide')}>
              Guide
            </button>
            <button aria-pressed={mobilePane === 'terminal'} onClick={() => setMobilePane('terminal')}>
              Terminal
            </button>
          </div>

          {showGuide && (
            <div className={mobilePane === 'guide' ? undefined : 'hide-mobile'} style={{ display: 'contents' }}>
              <GuidePane
                spec={spec}
                steps={(steps.length
                  ? steps
                  : spec.steps.map<SessionStep>((s) => ({ id: s.id, status: 'not_started', attempts: 0 }))
                ).map((s) =>
                  passedSteps.has(s.id) && s.status !== 'passed' ? { ...s, status: 'passed' as const } : s,
                )}
                activeStepId={activeStepId}
                onSelectStep={setActiveStepId}
                checks={checks}
                checkPending={checkPending}
                onVerify={(id) => void onVerify(id)}
                onCopy={(text) => {
                  void navigator.clipboard.writeText(text).then(
                    () => toast('Copied to clipboard'),
                    () => toast('Copy failed', 'bad'),
                  );
                }}
                onToast={toast}
                onQuiz={onQuiz}
                bridge={terminalBridge}
              />
            </div>
          )}

          <div className={`right-pane ${mobilePane === 'terminal' ? '' : 'hide-mobile'}`}>
            <div className="tab-strip">
              <button
                className={`tab ${rightTab === 'terminal' ? 'active' : ''}`}
                aria-pressed={rightTab === 'terminal'}
                onClick={() => setRightTab('terminal')}
              >
                <span className="dot dot-success" />
                Terminal
              </button>
              <button
                className={`tab ${rightTab === 'editor' ? 'active' : ''}`}
                aria-pressed={rightTab === 'editor'}
                onClick={() => setRightTab('editor')}
              >
                Puku editor
              </button>
              <span className="tab-status" title="Session status">
                <span className={`dot ${running ? 'dot-success' : 'dot-warning'}`} />
                {statusText}
              </span>
            </div>
            {rightTab === 'terminal' ? (
              <TerminalPane
                sessionId={session?.id ?? null}
                running={running}
                onWsState={setWsState}
                onTicketError={handleTicketError}
                onActivateServer={activateServer}
              />
            ) : (
              <EditorPane sessionId={session?.id ?? null} />
            )}
            <div className="pane-footer">
              <span>{machineLabel || 'environment profile pending'}</span>
              <span className="spacer" />
              <span>Lab time counts only while the environment runs</span>
            </div>
          </div>

          {showAi && (
            <AiPanelHost
              ref={aiRef}
              onAsk={onAsk}
              onClose={() => setShowAi(false)}
              onCodeHint={(code) => {
                if (!terminalBridge.isRunning()) {
                  toast('Start the lab to type commands', 'bad');
                  return;
                }
                terminalBridge.write(code);
              }}
            />
          )}
        </div>
      </div>

      <div className="toast-region" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.kind ?? ''}`}>
            {t.text}
          </div>
        ))}
      </div>
      <span className="sr-only" aria-live="polite">
        {displayState}
      </span>
    </div>
  );
}

/* AiPanelHost (separate module) exposes openDebug(result) via ref — see AiPanelHost.tsx */
