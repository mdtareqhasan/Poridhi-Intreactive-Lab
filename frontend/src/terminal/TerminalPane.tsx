import { useEffect, useRef, useState } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import { terminalBridge } from '../state/terminalBridge';
import { useTheme } from '../theme/ThemeProvider';

export type WsState = 'idle' | 'connecting' | 'open' | 'reconnecting' | 'closed';

interface Props {
  sessionId: string | null;
  running: boolean;
  onWsState?: (state: WsState) => void;
  onTicketError?: (message: string) => void;
  /**
   * Starts the lab's service inside the container (e.g. `service docker start`).
   * Without it the button is not rendered. Returns a short message to show the
   * student, or null when it already succeeded.
   */
  onActivateServer?: () => Promise<string | null>;
}

/**
 * xterm.js surface wired to the ticket-authenticated WebSocket (§6.4).
 * Reconnect uses a fresh ticket; the PTY lives in the container, not here.
 */
function xtermTheme(theme: string) {
  return theme === 'light'
    ? {
        background: '#efefea',
        foreground: '#16170f',
        cursor: '#4f54c9',
        selectionBackground: '#4f54c933',
        black: '#3a3c33', red: '#b0202f', green: '#1e6b36', yellow: '#8a4a0e',
        blue: '#4347b8', magenta: '#7a3b8f', cyan: '#0f766e', white: '#575a50',
        brightBlack: '#85887d', brightRed: '#c42b3d', brightGreen: '#268347',
        brightYellow: '#a35a12', brightBlue: '#555bd1', brightMagenta: '#9448ab',
        brightCyan: '#128a80', brightWhite: '#16170f',
      }
    : {
        background: '#0b0c0a',
        foreground: '#eeeee5',
        cursor: '#b0b3fc',
        selectionBackground: '#b0b3fc40',
      };
}

export function TerminalPane({ sessionId, running, onWsState, onTicketError, onActivateServer }: Props) {
  const { theme } = useTheme();
  const [activating, setActivating] = useState(false);
  const [activated, setActivated] = useState(false);
  // Terminal connects only on explicit activation (button or guide Run) — never
  // auto-attaches on lab open, so no shell/output spam before the student acts.
  const [terminalOn, setTerminalOn] = useState(false);
  const pendingRef = useRef<string[]>([]);
  useEffect(() => {
    setTerminalOn(false);
    pendingRef.current = [];
  }, [sessionId]);
  const hostRef = useRef<HTMLDivElement>(null);
  const termRef = useRef<Terminal | null>(null);
  const fitRef = useRef<FitAddon | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const stateRef = useRef<WsState>('idle');
  const retryRef = useRef(0);
  const timerRef = useRef<number | null>(null);
  // A closed socket whose ticket was rejected must not re-mint tickets forever: the
  // server rejects a used/expired ticket with 4401, which used to loop at 2/sec and
  // flood the toast region. Stop after a few consecutive auth failures.
  const authFailRef = useRef(0);

  // Live-switch the xterm palette when the app theme toggles (no reconnect needed).
  useEffect(() => {
    if (termRef.current) termRef.current.options.theme = xtermTheme(theme);
  }, [theme]);

  // Latest callbacks in refs: the WS effect below must NOT re-run when the parent
  // re-renders with a fresh inline callback identity — that cleanup closed the
  // socket and reconnected on every render (prompt spam + lost keystrokes).
  const onWsStateRef = useRef(onWsState);
  const onTicketErrorRef = useRef(onTicketError);
  useEffect(() => {
    onWsStateRef.current = onWsState;
    onTicketErrorRef.current = onTicketError;
  });

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    const term = new Terminal({
      fontFamily: "'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace",
      fontSize: 13,
      lineHeight: 1.5,
      cursorBlink: true,
      convertEol: true,
      scrollback: 2000,
      theme: xtermTheme(theme),
    });
    const fit = new FitAddon();
    term.loadAddon(fit);
    term.open(host);
    fit.fit();
    termRef.current = term;
    fitRef.current = fit;

    terminalBridge.setSink((text) => {
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ t: 'input', data: text }));
      } else if (pendingRef.current.length < 20) {
        pendingRef.current.push(text); // queued until the socket opens (guide Run clicked early)
      }
    });

    const onData = term.onData((data) => {
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ t: 'input', data }));
    });
    const onResize = term.onResize(({ cols, rows }) => {
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ t: 'resize', cols, rows }));
    });

    const ro = new ResizeObserver(() => {
      try {
        fit.fit();
      } catch {
        /* host hidden — ignore */
      }
    });
    ro.observe(host);

    return () => {
      ro.disconnect();
      onData.dispose();
      onResize.dispose();
      terminalBridge.setSink(null);
      term.dispose();
      termRef.current = null;
    };
  }, []);

  useEffect(() => {
    terminalBridge.setRunning(running && terminalOn && Boolean(sessionId));
    terminalBridge.setActivator(running && sessionId ? () => setTerminalOn(true) : null);
    return () => terminalBridge.setActivator(null);
  }, [sessionId, running, terminalOn]);

  useEffect(() => {

    function setState(next: WsState) {
      stateRef.current = next;
      onWsStateRef.current?.(next);
    }

    function stopAuthLoop() {
      authFailRef.current += 1;
      setState('closed');
      if (authFailRef.current >= 3) {
        onTicketErrorRef.current?.('Terminal authorisation failed — reload the lab to reconnect');
      }
    }

    // One toast per terminal failure episode — a dead container used to spam
    // an "attach failed" toast on every reconnect attempt.
    function notifyOnce(message: string) {
      if (authFailRef.current > 0) return;
      authFailRef.current = 1;
      onTicketErrorRef.current?.(message);
    }

    function scheduleReconnect() {
      retryRef.current = Math.min(retryRef.current + 1, 5);
      const delay = 500 * 2 ** (retryRef.current - 1);
      if (timerRef.current) window.clearTimeout(timerRef.current);
      timerRef.current = window.setTimeout(() => void connect(), delay);
    }

    async function connect() {
      if (!sessionId || !running) return;
      setState(retryRef.current > 0 ? 'reconnecting' : 'connecting');
      try {
        const res = await fetch(`/api/sessions/${sessionId}/terminal-ticket`, {
          method: 'POST',
          credentials: 'include',
        });
        if (!res.ok) {
          onTicketErrorRef.current?.(`Terminal ticket failed (${res.status})`);
          // Transient (network/5xx/409) failures retry with backoff; a 401/403 will not
          // fix itself, so stop instead of looping.
          if (res.status === 401 || res.status === 403 || res.status === 404 || res.status === 409) {
            stopAuthLoop();
          } else {
            setState('reconnecting');
            scheduleReconnect();
          }
          return;
        }
        const { ticket, wsPath } = (await res.json()) as { ticket: string; wsPath: string };
        const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const url = `${proto}://${window.location.host}${wsPath}?ticket=${encodeURIComponent(ticket)}`;
        const ws = new WebSocket(url);
        wsRef.current = ws;

        ws.onopen = () => {
          // Socket open != PTY attached: retry counter resets only when the
          // server confirms a running state (after a successful attach), so a
          // dead container backs off instead of reconnecting every ~0.5s.
          setState('connecting');
          const { cols, rows } = termRef.current ?? { cols: 80, rows: 24 };
          ws.send(JSON.stringify({ t: 'resize', cols, rows }));
          for (const queued of pendingRef.current.splice(0)) {
            ws.send(JSON.stringify({ t: 'input', data: queued }));
          }
        };
        ws.onmessage = (event) => {
          let frame: { t: string; data?: string; state?: string; message?: string; code?: number };
          try {
            frame = JSON.parse(event.data as string);
          } catch {
            return;
          }
          if (frame.t === 'output' && frame.data) termRef.current?.write(frame.data);
          else if (frame.t === 'error') {
            // 4401/4409/4500 are terminal for this socket: ticket/session/env is
            // unusable — toast once and stop, never reconnect-loop on it.
            if (frame.code === 4401 || frame.code === 4409 || frame.code === 4500) {
              notifyOnce(frame.message ?? 'terminal error');
              stopAuthLoop();
            } else {
              onTicketErrorRef.current?.(frame.message ?? 'terminal error');
            }
          }
          else if (frame.t === 'state') {
            if (frame.state === 'running') {
              retryRef.current = 0;
              setState('open');
            } else if (frame.state === 'reconnecting') setState('reconnecting');
          }
        };
        ws.onclose = (event) => {
          wsRef.current = null;
          if (event.code === 4400 || event.code === 4401 || event.code === 4409 || event.code === 4500) {
            stopAuthLoop();
            return;
          }
          setState('reconnecting');
          scheduleReconnect();
        };
        ws.onerror = () => setState('reconnecting');
      } catch {
        setState('reconnecting');
        scheduleReconnect();
      }
    }

    if (sessionId && running && terminalOn) {
      retryRef.current = 0;
      authFailRef.current = 0;
      void connect();
    } else {
      wsRef.current?.close();
      wsRef.current = null;
      setState('idle');
    }

    return () => {
      if (timerRef.current) window.clearTimeout(timerRef.current);
      const ws = wsRef.current;
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      wsRef.current = null;
    };
  }, [sessionId, running, terminalOn]);

  async function activate() {
    if (!onActivateServer || activating) return;
    setActivating(true);
    try {
      const problem = await onActivateServer();
      if (!problem) {
        setActivated(true);
        window.setTimeout(() => setActivated(false), 4000);
      }
    } finally {
      setActivating(false);
    }
  }

  return (
    <div className="terminal-wrap">
      {onActivateServer && (
        <div className="terminal-bar">
          <button
            className={`btn btn-primary terminal-activate ${activated ? 'is-done' : ''}`}
            onClick={() => void activate()}
            disabled={!running || activating}
            title={
              running
                ? 'Start the lab service inside your container (for example the Docker daemon)'
                : 'Start the lab first'
            }
          >
            {activating ? 'Activating…' : activated ? 'Server active ✓' : 'Activate Server'}
          </button>
          <span className="terminal-bar-note">
            {running
              ? 'Starts the service this lab needs before you run commands.'
              : 'Waiting for the environment…'}
          </span>
        </div>
      )}
      <div className="terminal-surface" ref={hostRef} />
      {!terminalOn && (
        <div className="terminal-off">
          <button
            className="btn btn-primary"
            disabled={!running}
            onClick={() => setTerminalOn(true)}
            title={running ? 'Connect the terminal to your lab container' : 'Waiting for the environment…'}
          >
            {running ? 'Activate Terminal' : 'Waiting for environment…'}
          </button>
          <span className="terminal-off-note">Terminal starts only when you activate it.</span>
        </div>
      )}
    </div>
  );
}
