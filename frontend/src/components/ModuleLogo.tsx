import type { CSSProperties } from 'react';

/**
 * Module / lab logos served from `public/logos/*.svg` (no remote fetches).
 * A logo is decoration for an already-labelled module or lab: the name stays the
 * text, the logo just sits next to it.
 */
const LOGOS: Record<string, string> = {
  linux: 'linux',
  ubuntu: 'linux',
  docker: 'docker',
  kubernetes: 'kubernetes',
  k8s: 'kubernetes',
  eks: 'kubernetes',
  aws: 'aws',
};

/** Resolve the logo key from a module, group or category string. */
export function logoKey(...candidates: (string | undefined | null)[]): string | null {
  for (const raw of candidates) {
    if (!raw) continue;
    const value = raw.toLowerCase();
    for (const [needle, key] of Object.entries(LOGOS)) {
      if (value === needle || value.includes(needle)) return key;
    }
  }
  return null;
}

export interface ModuleLogoProps {
  /** Any of module / group / category — the first recognizable one wins. */
  name?: string | null;
  alt?: string;
  size?: number;
  className?: string;
  style?: CSSProperties;
}

export function ModuleLogo({ name, alt, size = 18, className, style }: ModuleLogoProps) {
  const key = logoKey(name);
  if (!key) return null;
  return (
    <img
      className={`module-logo ${className ?? ''}`.trim()}
      src={`/logos/${key}.svg`}
      alt={alt ?? ''}
      width={size}
      height={size}
      loading="lazy"
      style={style}
      aria-hidden={alt ? undefined : 'true'}
    />
  );
}
