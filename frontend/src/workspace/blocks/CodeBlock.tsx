import { CopyIcon, PlayIcon } from './icons';
import type { TerminalBridge } from '../../state/terminalBridge';

interface Props {
  code: string;
  lang?: string;
  /** `command` blocks get a Run button; `code` blocks are copy-only (§4.3). */
  runnable?: boolean;
  bridge?: TerminalBridge;
  onToast?: (message: string) => void;
}

/** Code block anatomy (§2.4): lang + Run + Copy header, terminal-bg body. */
export function CodeBlock({ code, lang = 'bash', runnable = false, bridge, onToast }: Props) {
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      onToast?.('Copied to clipboard');
    } catch {
      onToast?.('Copy failed — select the text manually');
    }
  }

  return (
    <div className="code-block">
      <header>
        <span className="lang">{lang}</span>
        <span className="spacer" />
        {runnable && (
          <button
            className="run"
            title="Type this command into the terminal"
            onClick={() => {
              if (!bridge?.isRunning()) {
                // Terminal not activated yet: activate it and queue the command.
                if (bridge?.activate?.()) {
                  bridge.write(code);
                  onToast?.('Terminal activated — command queued');
                  return;
                }
                onToast?.('Start the lab to run commands');
                return;
              }
              bridge.write(code);
            }}
          >
            <PlayIcon />
            Run
          </button>
        )}
        <button className="copy" onClick={copy}>
          <CopyIcon />
          Copy
        </button>
      </header>
      <pre data-lenis-prevent>{code}</pre>
    </div>
  );
}

export function OutputBlock({ code }: { code: string }) {
  return (
    <div className="output-block">
      <header>EXPECTED OUTPUT · display only</header>
      <pre data-lenis-prevent>{code}</pre>
    </div>
  );
}

export { PlayIcon };
