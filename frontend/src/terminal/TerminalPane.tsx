import { useEffect, useRef } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import { terminalBridge } from '../state/terminalBridge';

export type WsState = 'idle' | 'connecting' | 'open' | 'reconnecting' | 'closed';

interface Props {
  sessionId: string | null;
  running: boolean;
  onWsState?: (state: WsState) => void;
  onTicketError?: (message: string) => void;
}

/**
 * xterm.js surface wired to the ticket-authenticated WebSocket (§6.4).
 * Reconnect uses a fresh ticket; the PTY lives in the container, not here.
 */
export function TerminalPane({ sessionId, running, onWsState, onTicketError }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const termRef = useRef<Terminal | null>(null);
  const fitRef = useRef<FitAddon | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const stateRef = useRef<WsState>('idle');
  const retryRef = useRef(0);
  const timerRef = useRef<number | null>(null);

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
      theme: {
        background: '#0b0c0a',
        foreground: '#eeeee5',
        cursor: '#b0b3fc',
        selectionBackground: '#b0b3fc40',
      },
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
    terminalBridge.setRunning(running && Boolean(sessionId));

    function setState(next: WsState) {
      stateRef.current = next;
      onWsState?.(next);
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
          onTicketError?.(`Terminal ticket failed (${res.status})`);
          return;
        }
        const { ticket, wsPath } = (await res.json()) as { ticket: string; wsPath: string };
        const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const url = `${proto}://${window.location.host}${wsPath}?ticket=${encodeURIComponent(ticket)}`;
        const ws = new WebSocket(url);
        wsRef.current = ws;

        ws.onopen = () => {
          retryRef.current = 0;
          setState('open');
          const { cols, rows } = termRef.current ?? { cols: 80, rows: 24 };
          ws.send(JSON.stringify({ t: 'resize', cols, rows }));
        };
        ws.onmessage = (event) => {
          let frame: { t: string; data?: string; state?: string; message?: string };
          try {
            frame = JSON.parse(event.data as string);
          } catch {
            return;
          }
          if (frame.t === 'output' && frame.data) termRef.current?.write(frame.data);
          else if (frame.t === 'error') onTicketError?.(frame.message ?? 'terminal error');
          else if (frame.t === 'state') setState(frame.state === 'reconnecting' ? 'reconnecting' : stateRef.current);
        };
        ws.onclose = (event) => {
          wsRef.current = null;
          if (event.code === 4400) {
            setState('closed');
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

    if (sessionId && running) {
      retryRef.current = 0;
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
  }, [sessionId, running, onWsState, onTicketError]);

  return <div className="terminal-surface" ref={hostRef} />;
}
