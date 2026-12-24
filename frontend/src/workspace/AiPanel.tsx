import { useState } from 'react';
import { Icon } from '../components/Icon';
import type { AiResponse } from '../api/types';

type Mode = 'explain' | 'hint' | 'debug';

interface Message {
  role: 'ai' | 'me';
  text: string;
  nextActions?: string[];
  code?: string | null;
  confidence?: string;
}

interface Props {
  onAsk: (mode: Mode, message: string) => Promise<AiResponse>;
  onClose?: () => void;
  /** Pre-filled debug prompt from a failed check (§9). */
  prefill?: { mode: Mode; message: string } | null;
  onCodeHint?: (code: string) => void;
}

const SUGGESTIONS = ['Explain what I just did', 'What should I do next?', 'Why did my command fail?'];

/** Docked third column (S7b): Explain / Hint / Debug tabs, chat, suggestion chips. */
export function AiPanel({ onAsk, onClose, prefill, onCodeHint }: Props) {
  const [mode, setMode] = useState<Mode>(prefill?.mode ?? 'explain');
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'ai',
      text: "I'm Puku AI. I can explain your current step, give a hint, or help debug what you see — based on your current step.",
    },
  ]);
  const [input, setInput] = useState(prefill?.message ?? '');
  const [pending, setPending] = useState(false);

  async function send(text: string) {
    const message = text.trim();
    if (!message || pending) return;
    setMessages((m) => [...m, { role: 'me', text: message }]);
    setInput('');
    setPending(true);
    try {
      const res = await onAsk(mode, message);
      setMessages((m) => [
        ...m,
        {
          role: 'ai',
          text: res.summary,
          nextActions: res.nextActions,
          code: res.code,
          confidence: res.confidence,
        },
      ]);
    } catch (e) {
      setMessages((m) => [...m, { role: 'ai', text: `The assistant is unavailable right now: ${(e as Error).message}` }]);
    } finally {
      setPending(false);
    }
  }

  return (
    <aside className="ai-panel" aria-label="Puku AI Assistant">
      <div className="ai-head">
        Puku AI Assistant
        <span className="spacer" />
        {onClose && (
          <button className="icon-btn" aria-label="Close assistant" onClick={onClose}>
            <Icon name="x" size={14} />
          </button>
        )}
      </div>

      <div className="ai-tabs" role="tablist">
        {(['explain', 'hint', 'debug'] as Mode[]).map((m) => (
          <button key={m} role="tab" aria-selected={mode === m} onClick={() => setMode(m)}>
            {m === 'explain' ? 'Explain' : m === 'hint' ? 'Hint' : 'Debug'}
          </button>
        ))}
      </div>

      <div className="ai-messages">
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.text}
            {m.code && (
              <div style={{ marginTop: 8 }}>
                <div className="micro" style={{ marginBottom: 4 }}>
                  Suggested (never auto-run)
                </div>
                <pre
                  className="mono"
                  style={{
                    margin: 0,
                    padding: '8px 10px',
                    background: 'var(--c-terminal)',
                    borderRadius: 3,
                    overflowX: 'auto',
                    fontSize: 12,
                  }}
                >
                  {m.code}
                </pre>
                {onCodeHint && (
                  <button className="btn" style={{ marginTop: 6, height: 26 }} onClick={() => onCodeHint(m.code as string)}>
                    Type it into the terminal
                  </button>
                )}
              </div>
            )}
            {m.nextActions && m.nextActions.length > 0 && (
              <div className="actions">
                {m.nextActions.map((a, k) => (
                  <div key={k} className="micro" style={{ textTransform: 'none', letterSpacing: 0 }}>
                    · {a}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {pending && <div className="bubble ai">Thinking…</div>}
      </div>

      <div className="ai-suggestions">
        {SUGGESTIONS.map((s) => (
          <button key={s} onClick={() => void send(s)}>
            {s}
          </button>
        ))}
      </div>

      <form
        className="ai-input"
        onSubmit={(e) => {
          e.preventDefault();
          void send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Puku AI…"
          aria-label="Ask Puku AI"
        />
        <button type="submit" aria-label="Send" disabled={pending || !input.trim()}>
          <Icon name="send" size={14} />
        </button>
      </form>
    </aside>
  );
}

export type { Mode as AiMode, Message as AiMessage };
