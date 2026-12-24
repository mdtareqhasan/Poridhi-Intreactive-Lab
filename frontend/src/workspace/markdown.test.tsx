import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Markdown } from './markdown';

describe('Markdown inline renderer', () => {
  it('renders inline code and bold as real elements, never raw HTML', () => {
    const { container } = render(<Markdown md="Type **bold** and read `ls`." idPrefix="t" />);
    expect(container.querySelector('strong')?.textContent).toBe('bold');
    expect(container.querySelector('code')?.textContent).toBe('ls');
  });

  it('renders code inside a bold-lead list item (the S3/S4 pattern)', () => {
    const { container } = render(
      <Markdown md="**`pwd`** — print the current path" idPrefix="b" />,
    );
    expect(container.querySelector('strong code')?.textContent).toBe('pwd');
    expect(container.querySelector('strong')?.textContent).toBe('pwd');
    expect(container.textContent).toContain('print the current path');
    expect(container.textContent).not.toContain('**');
  });

  it('does not insert markup found in the source text', () => {
    const { container } = render(
      <Markdown md={'hello <img src=x onerror=alert(1)>'} idPrefix="x" />,
    );
    expect(container.querySelector('img')).toBeNull();
    expect(container.textContent).toContain('<img');
  });

  it('splits paragraphs and ordered/unordered lists', () => {
    const { container } = render(
      <Markdown md={'Para one.\n\n1. first\n2. second\n\n- a\n- b'} idPrefix="m" />,
    );
    expect(container.querySelectorAll('p')).toHaveLength(1);
    expect(container.querySelectorAll('ol li')).toHaveLength(2);
    expect(container.querySelectorAll('ul li')).toHaveLength(2);
  });
});
