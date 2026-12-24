import type { ReactNode } from 'react';

/**
 * Generic SVG exhibit primitives (§5.6). Technology-specific icons/shapes belong in the
 * exhibit's own file, never here — these serve any category.
 */
export const PALETTE = {
  outer: '#E8B187',
  middle: '#94C7A0',
  inner: '#B0B3FC',
  danger: '#FF9198',
  ink: '#EEEEE5',
  muted: '#9DA193',
  panel: '#22232A',
  panelAlt: '#2A2E3A',
  bg: '#151614',
  dot: '#2A2C28',
};

export function ExhibitDefs() {
  return (
    <defs>
      <pattern id="hatch" width="24" height="24" patternUnits="userSpaceOnUse">
        <rect width="24" height="24" fill={PALETTE.bg} />
        <circle cx="3" cy="3" r="1.1" fill={PALETTE.dot} />
      </pattern>
      <marker id="arr" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto">
        <path d="M0,0 L7,3 L0,6 Z" fill={PALETTE.ink} />
      </marker>
      <marker id="arrG" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto">
        <path d="M0,0 L7,3 L0,6 Z" fill={PALETTE.middle} />
      </marker>
      <marker id="arrR" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto">
        <path d="M0,0 L7,3 L0,6 Z" fill={PALETTE.outer} />
      </marker>
    </defs>
  );
}

export function HatchBg({ width = 800, height = 440 }: { width?: number; height?: number }) {
  return <rect width={width} height={height} fill="url(#hatch)" />;
}

export interface ZoneProps {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  color: 'outer' | 'middle' | 'inner' | 'danger';
  dim?: boolean;
  highlight?: boolean;
  onSelect?: () => void;
  children?: ReactNode;
}

/** Nested containment zone: rx14, stroke 2.2, dash 9 6, 13% fill (§5.2). */
export function Zone({ x, y, w, h, label, color, dim, highlight, onSelect, children }: ZoneProps) {
  const stroke = PALETTE[color];
  const opacity = dim ? 0.35 : 1;
  return (
    <g className={onSelect ? 'zone-hit' : undefined} onClick={onSelect} opacity={opacity}>
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={14}
        fill={stroke}
        fillOpacity={highlight ? 0.2 : 0.13}
        stroke={stroke}
        strokeWidth={highlight ? 3 : 2.2}
        strokeDasharray="9 6"
      />
      <text x={x + 14} y={y + 24} className="lbl" fill={stroke} style={{ fontSize: 13.5 }}>
        {label}
      </text>
      {children}
    </g>
  );
}

export function Chip({
  x,
  y,
  label,
  width,
  mono,
}: {
  x: number;
  y: number;
  label: string;
  width?: number;
  mono?: boolean;
}) {
  const w = width ?? Math.max(52, label.length * 7.4 + 20);
  return (
    <g>
      <rect x={x} y={y} width={w} height={22} rx={11} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.3} />
      <text
        x={x + w / 2}
        y={y + 15}
        textAnchor="middle"
        className={mono ? 'lbl mono' : 'lbl'}
        style={{ fontSize: 11.5 }}
      >
        {label}
      </text>
    </g>
  );
}

export function FlowArrow({
  d,
  kind = 'ink',
  anim,
}: {
  d: string;
  kind?: 'ink' | 'success' | 'outer';
  anim?: boolean;
}) {
  const marker = kind === 'success' ? 'url(#arrG)' : kind === 'outer' ? 'url(#arrR)' : 'url(#arr)';
  const color = kind === 'success' ? PALETTE.middle : kind === 'outer' ? PALETTE.outer : PALETTE.ink;
  return (
    <path
      d={d}
      fill="none"
      stroke={color}
      strokeWidth={2}
      markerEnd={marker}
      className={anim ? 'dashanim' : undefined}
      strokeDasharray={anim ? undefined : '7 5'}
    />
  );
}

/** Developer figure: head/shoulders/laptop with 3 code-bar lines (S3 library shape). */
export function DevFigure({ x, y, label }: { x: number; y: number; label?: string }) {
  return (
    <g>
      <rect x={x - 46} y={y - 10} width={92} height={64} rx={10} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.6} />
      <circle cx={x} cy={y + 8} r={11} fill="none" stroke={PALETTE.ink} strokeWidth={1.8} />
      <path d={`M${x - 20} ${y + 34} a20 14 0 0 1 40 0`} fill="none" stroke={PALETTE.ink} strokeWidth={1.8} />
      <rect x={x - 26} y={y + 42} width={52} height={4} rx={2} fill={PALETTE.ink} opacity={0.65} />
      <rect x={x - 26} y={y + 50} width={38} height={4} rx={2} fill={PALETTE.ink} opacity={0.45} />
      <rect x={x - 26} y={y + 58} width={46} height={4} rx={2} fill={PALETTE.ink} opacity={0.3} />
      {label && (
        <text x={x} y={y + 78} textAnchor="middle" className="lbl">
          {label}
        </text>
      )}
    </g>
  );
}

/** Browser window with traffic lights, URL bar and gloss polygon. */
export function BrowserWindow({ x, y, url, label }: { x: number; y: number; url?: string; label?: string }) {
  return (
    <g>
      <rect x={x} y={y} width={200} height={126} rx={10} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.6} />
      <rect x={x + 1} y={y + 1} width={198} height={24} rx={9} fill={PALETTE.panelAlt} />
      <circle cx={x + 16} cy={y + 13} r={4} fill="#e5534b" />
      <circle cx={x + 30} cy={y + 13} r={4} fill="#e8a33a" />
      <circle cx={x + 44} cy={y + 13} r={4} fill="#94C7A0" />
      <rect x={x + 60} y={y + 6} width={126} height={14} rx={7} fill="#151614" stroke={PALETTE.muted} strokeWidth={0.8} />
      {url && (
        <text x={x + 68} y={y + 16} className="sub mono" style={{ fontSize: 9.5 }}>
          {url}
        </text>
      )}
      <polygon points={`${x + 60},${y + 32} ${x + 180},${y + 32} ${x + 150},${y + 56} ${x + 30},${y + 56}`} fill="#ffffff08" />
      <rect x={x + 20} y={y + 70} width={130} height={8} rx={4} fill={PALETTE.ink} opacity={0.35} />
      <rect x={x + 20} y={y + 88} width={96} height={8} rx={4} fill={PALETTE.ink} opacity={0.2} />
      {label && (
        <text x={x + 100} y={y + 116} textAnchor="middle" className="sub">
          {label}
        </text>
      )}
    </g>
  );
}

/** Terminal surface shape: prompt lines inside a dark panel. */
export function ServerPanel({ x, y, lines, label }: { x: number; y: number; lines: string[]; label?: string }) {
  const height = 34 + lines.length * 18;
  return (
    <g>
      <rect x={x} y={y} width={230} height={height} rx={10} fill="#0b0c0a" stroke={PALETTE.ink} strokeWidth={1.6} />
      <rect x={x + 1} y={y + 1} width={228} height={22} rx={9} fill={PALETTE.panel} />
      <circle cx={x + 16} cy={y + 12} r={3.5} fill="#94C7A0" className="health" />
      {label && (
        <text x={x + 30} y={y + 16} className="sub mono" style={{ fontSize: 10 }}>
          {label}
        </text>
      )}
      {lines.map((line, i) => (
        <text key={i} x={x + 14} y={y + 44 + i * 18} className="lbl mono" style={{ fontSize: 10.5 }}>
          {line}
        </text>
      ))}
    </g>
  );
}

/** Directory/folder actor. */
export function FolderBox({ x, y, label, w = 96, h = 62 }: { x: number; y: number; label: string; w?: number; h?: number }) {
  return (
    <g>
      <path
        d={`M${x} ${y + 12} h${w * 0.4} l10 10 h${w * 0.6 - 10} v${h - 22} h${-w} z`}
        fill={PALETTE.panel}
        stroke={PALETTE.ink}
        strokeWidth={1.6}
      />
      <text x={x + w / 2} y={y + h / 2 + 6} textAnchor="middle" className="lbl mono" style={{ fontSize: 12 }}>
        {label}
      </text>
    </g>
  );
}

/** File actor. */
export function FileBox({ x, y, label }: { x: number; y: number; label: string }) {
  return (
    <g>
      <path d={`M${x} ${y} h40 l14 14 v48 h-54 z`} fill={PALETTE.panel} stroke={PALETTE.ink} strokeWidth={1.6} />
      {/* file glyph body intentionally simple — a document with a folded corner */}
      <path d={`M${x + 40} ${y} v14 h14`} fill="none" stroke={PALETTE.ink} strokeWidth={1.4} />
      <text x={x + 27} y={y + 44} textAnchor="middle" className="lbl mono" style={{ fontSize: 10 }}>
        {label}
      </text>
    </g>
  );
}
