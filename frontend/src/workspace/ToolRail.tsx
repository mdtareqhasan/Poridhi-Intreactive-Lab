import { Icon, PukuMark } from '../components/Icon';

export type PaneTool = 'guide' | 'terminal' | 'editor';

interface Props {
  active: PaneTool;
  onSelect: (tool: PaneTool) => void;
  onEndSession: () => void;
  onToggleGuide: () => void;
  showAi: boolean;
  onToggleAi: () => void;
}

/** 52px tool rail (§2.4) — terminal active by default; End session at the bottom. */
export function ToolRail({ active, onSelect, onEndSession, onToggleGuide, showAi, onToggleAi }: Props) {
  return (
    <div className="tool-rail" role="toolbar" aria-label="Lab tools">
      <button className="rail-btn" onClick={onToggleGuide} aria-label="Toggle lab guide">
        <Icon name="panel" size={16} />
        <span className="tip">Lab guide</span>
      </button>
      <button
        className="rail-btn"
        aria-label="Load balancer (post-MVP)"
        onClick={() => undefined}
      >
        <Icon name="network" size={16} />
        <span className="tip">Load balancer (post-MVP)</span>
      </button>
      <button
        className={`rail-btn ${active === 'terminal' ? 'active' : ''}`}
        onClick={() => onSelect('terminal')}
        aria-label="Terminal"
        aria-pressed={active === 'terminal'}
      >
        <Icon name="terminal" size={16} />
        <span className="tip">Terminal</span>
      </button>
      <button
        className={`rail-btn ${active === 'editor' ? 'active' : ''}`}
        onClick={() => onSelect('editor')}
        aria-label="Puku editor"
        aria-pressed={active === 'editor'}
      >
        <PukuMark size={17} />
        <span className="tip">Puku editor</span>
      </button>
      <button className="rail-btn" aria-label="Cloud tray (post-MVP)" onClick={() => undefined}>
        <Icon name="cloud" size={16} />
        <span className="tip">Cloud tray (post-MVP)</span>
      </button>
      <button className="rail-btn" aria-label="Puku AI Assistant" onClick={onToggleAi} aria-pressed={showAi}>
        <Icon name="send" size={16} />
        <span className="tip">{showAi ? 'Hide' : 'Show'} Puku AI Assistant</span>
      </button>

      <span style={{ flex: 1 }} />

      <button className="rail-btn end" onClick={onEndSession} aria-label="End session">
        <Icon name="power" size={16} />
        <span className="tip">End session</span>
      </button>
    </div>
  );
}
