import type { CSSProperties } from 'react';

/** Lucide-style 1.8px stroke icons at 13–18px (§2.6). Paths are local copies, never fetched. */
const PATHS: Record<string, string> = {
  home: 'M3 10.5 12 3l9 7.5M5.5 9.5V21h13V9.5',
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z',
  progress: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  trophy: 'M8 4h8v5a4 4 0 0 1-8 0zM5 6H3v2a3 3 0 0 0 3 3M19 6h2v2a3 3 0 0 1-3 3M9 20h6M12 13v7',
  search: 'M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16zM21 21l-4.3-4.3',
  bell: 'M18 8a6 6 0 1 0-12 0c0 7-3 8-3 8h18s-3-1-3-8M13.7 21a2 2 0 0 1-3.4 0',
  sun: 'M12 17a5 5 0 1 1 0-10 5 5 0 0 1 0 10zM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4',
  moon: 'M21 12.8A8.5 8.5 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z',
  flame: 'M12 22c4 0 7-2.7 7-6.5 0-4.5-4-6.5-3-11.5-3 1-6 4-6 8 0-1-1-2.5-1.5-3C7 11 5 12.5 5 15.5 5 19.3 8 22 12 22z',
  circle: 'M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18z',
  stopwatch: 'M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 10v4M9 2h6',
  panel: 'M3 4h18v16H3zM9 4v16',
  terminal: 'M4 17l6-5-6-5M12 19h8',
  power: 'M12 4v8M7.5 6.5a7 7 0 1 0 9 0',
  expand: 'M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7',
  copy: 'M9 9h10v12H9zM5 15H3V3h12v2',
  play: 'M6 4l14 8-14 8z',
  pause: 'M7 4h4v16H7zM13 4h4v16h-4z',
  chevronLeft: 'M15 6l-6 6 6 6',
  chevronRight: 'M9 6l6 6-6 6',
  chevronDown: 'M6 9l6 6 6-6',
  arrowLeft: 'M19 12H5M11 6l-6 6 6 6',
  file: 'M14 3H7v18h10V7zM14 3v4h4',
  clock: 'M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18zM12 7v5l3 2',
  alert: 'M12 3 2 20h20L12 3zM12 9v5M12 17h.01',
  check: 'M4 12.5 9.5 18 20 6.5',
  x: 'M6 6l12 12M18 6 6 18',
  send: 'M4 20 21 12 4 4l3 8z',
  menu: 'M4 7h16M4 12h16M4 17h16',
  lock: 'M6 11h12v10H6zM9 11V7a3 3 0 0 1 6 0v4',
  cloud: 'M6 18h11a4 4 0 0 0 .5-8 6 6 0 0 0-11.6 2A3 3 0 0 0 6 18z',
  network: 'M12 3v6M12 9H6v4M12 9h6v4M4 13h4v4H4zM16 13h4v4h-4zM10 17h4v4h-4z',
};

export interface IconProps {
  name: keyof typeof PATHS | string;
  size?: number;
  className?: string;
  style?: CSSProperties;
}

export function Icon({ name, size = 15, className, style }: IconProps) {
  const d = PATHS[name] ?? PATHS.circle;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      className={className}
      style={style}
    >
      <path d={d} />
    </svg>
  );
}

/** The Puku gradient “P” mark (§2.4 tool rail) — gradient stops reused verbatim. */
export function PukuMark({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="pukuP" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#0718D2" />
          <stop offset="55%" stopColor="#D08BFF" />
          <stop offset="100%" stopColor="#A4ABFF" />
        </linearGradient>
      </defs>
      <path
        d="M7.5 21V4.2c0-.66.54-1.2 1.2-1.2h4.9a5.9 5.9 0 0 1 0 11.8h-3.6"
        fill="none"
        stroke="url(#pukuP)"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
    </svg>
  );
}
