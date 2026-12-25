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

/**
 * Word-boundary match, not substring: "eks" inside "EKS" must not decide the logo for
 * an AWS lab ("Deploying an EKS Cluster" is an AWS lab, not a Kubernetes one).
 */
function matches(value: string, needle: string): boolean {
  return new RegExp(`(^|[^a-z0-9])${needle}([^a-z0-9]|$)`).test(value);
}

/**
 * Resolve the logo key. The first candidate that names a module (group/module) wins;
 * the label text is only a fallback, so a lab titled "… on EKS" stays an AWS logo.
 */
export function logoKey(...candidates: (string | undefined | null)[]): string | null {
  for (const raw of candidates) {
    if (!raw) continue;
    const value = raw.toLowerCase();
    // The candidate may already be a bare logo key (see logoKey call sites).
    if (value in LOGOS) return LOGOS[value];
    for (const [needle, key] of Object.entries(LOGOS)) {
      if (matches(value, needle)) return key;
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
