import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { BlockRenderer, type RenderCtx } from './BlockRenderer';
import type { Block } from '../api/types';

const ctx: RenderCtx = {
  specVersion: 1,
  stepId: 'step-1',
  stepCommands: ['pwd'],
  onToast: () => undefined,
};

describe('BlockRenderer registry', () => {
  it('renders every MVP block type through the registry', () => {
    const blocks: Block[] = [
      { type: 'heading', level: 3, text: 'Try it' },
      { type: 'text', md: 'Hello **bold**' },
      { type: 'list', items: ['one', 'two'] },
      { type: 'command', lang: 'bash', code: 'pwd' },
      { type: 'code', lang: 'yaml', code: 'a: 1' },
      { type: 'output', code: '/home/student' },
      { type: 'callout', variant: 'warning', text: 'careful' },
      { type: 'table', header: ['a', 'b'], rows: [['1', '2']] },
    ];

    const { container } = render(
      <>
        {blocks.map((b, i) => (
          <BlockRenderer key={i} block={b} ctx={ctx} />
        ))}
      </>,
    );

    expect(screen.getByRole('heading', { name: 'Try it' })).toBeTruthy();
    expect(container.querySelectorAll('.code-block')).toHaveLength(2);
    expect(container.querySelector('.output-block')?.textContent).toContain('display only');
    expect(container.querySelector('.callout')).toBeTruthy();
    expect(container.querySelectorAll('.guide-table tbody tr')).toHaveLength(1);
  });

  it('shows an explicit card for an unknown block type instead of dropping it', () => {
    const { container } = render(
      <BlockRenderer block={{ type: 'holo-card', id: 'x' }} ctx={ctx} />,
    );
    const card = container.querySelector('.unsupported-block');
    expect(card?.textContent).toContain('holo-card');
    expect(card?.textContent).toContain('spec version 1');
  });

  it('renders a command block with a Run button but never auto-runs it', () => {
    let typed = '';
    const bridge = {
      isRunning: () => true,
      write: (text: string) => {
        typed += text;
      },
    };
    render(<BlockRenderer block={{ type: 'command', code: 'ls -la' }} ctx={{ ...ctx, bridge }} />);
    const run = screen.getByRole('button', { name: /Run/i });
    expect(typed).toBe(''); // content must never execute itself (§3.4)
    run.click();
    // The bridge appends the newline (terminalBridge.write), the block passes the raw text.
    expect(typed).toBe('ls -la');
  });

  it('does not type into the terminal while no session is running', () => {
    let typed = '';
    const bridge = {
      isRunning: () => false,
      write: (text: string) => {
        typed += text;
      },
    };
    render(<BlockRenderer block={{ type: 'command', code: 'ls' }} ctx={{ ...ctx, bridge }} />);
    screen.getByRole('button', { name: /Run/i }).click();
    expect(typed).toBe('');
  });

  it('renders a quiz block with radio options', () => {
    const { container } = render(
      <BlockRenderer
        block={{
          type: 'quiz',
          id: 'quiz-1',
          question: 'What does cd .. do?',
          options: ['up', 'down'],
          answer: 0,
        }}
        ctx={ctx}
      />,
    );
    expect(container.querySelectorAll('input[type=radio]')).toHaveLength(2);
  });
});
