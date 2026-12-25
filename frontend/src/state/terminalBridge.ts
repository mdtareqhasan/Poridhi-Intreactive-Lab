/** The only channel from guide content into the running terminal (§3.4: Run types, never executes). */
export interface TerminalBridge {
  isRunning(): boolean;
  write(text: string): void;
  /** Ask the terminal pane to activate (connect) — used by guide Run buttons. */
  activate?(): boolean;
}

class Bridge implements TerminalBridge {
  private sink: ((text: string) => void) | null = null;
  private activator: (() => void) | null = null;
  private running = false;

  setSink(sink: ((text: string) => void) | null) {
    this.sink = sink;
  }

  setActivator(activator: (() => void) | null) {
    this.activator = activator;
  }

  setRunning(running: boolean) {
    this.running = running;
  }

  isRunning() {
    return this.running && this.sink !== null;
  }

  activate(): boolean {
    if (!this.activator) return false;
    this.activator();
    return true;
  }

  write(text: string) {
    this.sink?.(text.endsWith('\n') ? text : `${text}\n`);
  }
}

export const terminalBridge = new Bridge();
