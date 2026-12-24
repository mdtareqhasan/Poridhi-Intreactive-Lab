import type { ComponentType } from 'react';
import { filesystemTree } from './linux/filesystem-tree';
import { createFile } from './linux/create-file';
import { permissions } from './linux/permissions';

export interface ExhibitStep {
  id: string;
  title: string;
  narration: string;
  witnesses?: Record<string, string>;
  highlight?: string[];
}

export interface ExhibitDef {
  id: string;
  letter: string;
  title: string;
  caption: string;
  textVersion: string;
  steps: ExhibitStep[];
  Stage: ComponentType<{ stepIndex: number }>;
}

/** Content references exhibits by id only (§5.3); unknown ids render an explicit card. */
export const EXHIBITS: Record<string, ExhibitDef> = {
  [filesystemTree.id]: filesystemTree,
  [createFile.id]: createFile,
  [permissions.id]: permissions,
};

export function getExhibit(id: string): ExhibitDef | undefined {
  return EXHIBITS[id];
}
