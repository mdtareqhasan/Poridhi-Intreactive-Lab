import { describe, expect, it } from 'vitest';
import { logoKey } from './ModuleLogo';

describe('logoKey', () => {
  it('gives an AWS lab the AWS logo even when its title says EKS', () => {
    expect(
      logoKey('aws', 'aws', 'Deploying an EKS Cluster and Pac-Man Web Application'),
    ).toBe('aws');
  });

  it('keeps a Kubernetes lab on the Kubernetes logo', () => {
    expect(logoKey('kubernetes', 'kubernetes', 'Create and execute commands in a pod')).toBe(
      'kubernetes',
    );
  });

  it('gives Docker and Linux labs their own logos', () => {
    expect(logoKey('docker', 'docker', 'Docker bind mounts')).toBe('docker');
    expect(logoKey('linux', 'linux', 'Linux files and directories')).toBe('linux');
  });

  it('does not match a key inside an unrelated word', () => {
    // "eks" as a substring used to hijack AWS labs; a word boundary is required.
    expect(logoKey('aws', 'aws', 'EKS cluster')).toBe('aws');
    expect(logoKey('bexksomething')).toBeNull();
  });

  it('prefers the module candidate over the free-text title', () => {
    expect(logoKey('aws', 'Deploying on Kubernetes')).toBe('aws');
  });

  it('accepts an already-resolved key', () => {
    expect(logoKey('aws')).toBe('aws');
  });
});
