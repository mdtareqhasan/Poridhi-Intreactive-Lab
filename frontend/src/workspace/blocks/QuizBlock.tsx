import { useState } from 'react';
import type { Block } from '../../api/types';
import { Markdown } from '../markdown';

interface Props {
  block: Block;
  /** When provided, the attempt is submitted to the server (workspace). Preview only shows it. */
  onSubmit?: (blockId: string, choice: number) => Promise<boolean>;
}

/** Concept-check quiz block — completion ≠ understanding (S2). */
export function QuizBlock({ block, onSubmit }: Props) {
  const [choice, setChoice] = useState<number | null>(null);
  const [result, setResult] = useState<boolean | null>(null);
  const [pending, setPending] = useState(false);
  const options = block.options ?? [];

  async function submit() {
    if (choice === null) return;
    if (!onSubmit) {
      setResult(choice === block.answer);
      return;
    }
    setPending(true);
    try {
      setResult(await onSubmit(block.id ?? '', choice));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="quiz-block">
      <p className="quiz-question">{block.question}</p>
      <div className="quiz-options" role="group" aria-label={block.question}>
        {options.map((option, i) => (
          <label key={i} className="quiz-option">
            <input
              type="radio"
              name={`quiz-${block.id ?? block.question}`}
              checked={choice === i}
              onChange={() => {
                setChoice(i);
                setResult(null);
              }}
            />
            <span>
              <Markdown md={option} idPrefix={`q${i}`} />
            </span>
          </label>
        ))}
      </div>
      <div className="quiz-actions">
        <button className="btn" disabled={choice === null || pending} onClick={submit}>
          {pending ? 'Checking…' : 'Check answer'}
        </button>
        {result !== null && (
          <span className={result ? 'quiz-result ok' : 'quiz-result bad'}>
            {result ? 'Correct' : 'Not quite — re-read the step and try again.'}
          </span>
        )}
      </div>
    </div>
  );
}
