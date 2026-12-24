import { forwardRef, useImperativeHandle, useState } from 'react';
import { AiPanel, type AiMode } from './AiPanel';
import type { AiResponse, CheckResponse } from '../api/types';

export interface AiPanelHandle {
  /** Pre-fill Debug mode with the failing check evidence (§9 failure UX). */
  openDebug(result: CheckResponse): void;
}

interface Props {
  onAsk: (mode: AiMode, message: string) => Promise<AiResponse>;
  onClose: () => void;
  onCodeHint: (code: string) => void;
}

export const AiPanelHost = forwardRef<AiPanelHandle, Props>(function AiPanelHost({ onAsk, onClose, onCodeHint }, ref) {
  const [prefill, setPrefill] = useState<{ mode: AiMode; message: string } | null>(null);
  const [key, setKey] = useState(0);

  useImperativeHandle(ref, () => ({
    openDebug(result: CheckResponse) {
      const failing = result.results.filter((r) => r.status === 'fail');
      const detail = failing
        .map((f) =>
          [
            `${f.checkId}: exit ${f.evidence.exitCode}`,
            (f.evidence.stdout ?? '').trim(),
            (f.evidence.stderr ?? '').trim(),
            `argv: ${f.evidence.argv.join(' ')}`,
          ]
            .filter(Boolean)
            .join(' — '),
        )
        .join(' | ');
      setPrefill({ mode: 'debug', message: `My checks for ${result.stepId} failed. ${detail}` });
      setKey((k) => k + 1);
    },
  }));

  return <AiPanel key={key} onAsk={onAsk} onClose={onClose} prefill={prefill} onCodeHint={onCodeHint} />;
});
