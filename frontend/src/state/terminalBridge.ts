/** The only channel from guide content into the running terminal (§3.4: Run types, never executes). */
export interface TerminalBridge {
  isRunning(): boolean;
  write(text: string): void;
}

class Bridge implements TerminalBridge {
  private sink: ((text: string) => void) | null = null;
  private running = false;

  setSink(sink: ((text: string) => void) | null) {
    this.sink = sink;
  }

  setRunning(running: boolean) {
    this.running = running;
  }

  isRunning() {
    return this.running && this.sink !== null;
  }

  write(text: string) {
    this.sink?.(text.endsWith('\n') ? text : `${text}\n`);
  }
}

export const terminalBridge = new Bridge();
