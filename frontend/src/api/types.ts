/** Shared API/DTO types — mirror §4.2 spec schema and §21.1 examples. */

export type BlockType =
  | 'heading'
  | 'text'
  | 'list'
  | 'command'
  | 'code'
  | 'output'
  | 'diagram'
  | 'image'
  | 'callout'
  | 'table'
  | 'quiz'
  | 'checkCard';

export interface Block {
  type: BlockType | string;
  id?: string;
  level?: number;
  text?: string;
  md?: string;
  items?: string[];
  lang?: string;
  code?: string;
  exhibit?: string;
  image?: string;
  alt?: string;
  variant?: 'warning' | 'info';
  header?: string[];
  rows?: string[][];
  question?: string;
  options?: string[];
  answer?: number;
  checks?: string[];
  stepId?: string;
  title?: string;
}

export interface Step {
  id: string;
  title: string;
  checks: string[];
  blocks: Block[];
}

export interface EnvironmentRef {
  profile: string;
}

export interface LabSpec {
  specVersion: number;
  lab: {
    id: string;
    title: string;
    category: string;
    module: string;
    level: string;
    durationMin: number;
    environment: EnvironmentRef;
    objectives: string[];
  };
  steps: Step[];
  conceptCheck?: { quizBlockIds: string[] };
}

export interface LabSummary {
  id: string;
  title: string;
  category: string;
  module: string;
  level: string;
  durationMin: number;
  steps: number;
  checks: string[];
  latestVersion: string | null;
  order: number;
  wordmark: string;
}

export interface LabGroupModule {
  group: string;
  module: string;
  title: string;
  labs: LabSummary[];
}

export interface SessionStep {
  id: string;
  status: 'not_started' | 'locked' | 'in_progress' | 'passed' | 'failed';
  attempts: number;
}

export interface SessionOut {
  id: string;
  labId: string;
  labVersion: string;
  state: 'requested' | 'provisioning' | 'running' | 'reconnecting' | 'checking' | 'passed' | 'failed' | 'ending' | 'ended' | 'expired' | 'error';
  endsAt: string | null;
  createdAt: string;
  machine?: string | null;
  vmIp?: string | null;
  steps?: SessionStep[];
}

export interface CheckResult {
  checkId: string;
  status: 'pass' | 'fail';
  evidence: {
    argv: string[];
    exitCode: number;
    stdout?: string;
    stderr?: string;
    durationMs: number;
    ts?: string;
  };
  reason?: string;
}

export interface CheckResponse {
  stepId: string;
  passed: boolean;
  attempt: number;
  results: CheckResult[];
  /** True when the step declares no check ids (guide-only content): nothing to run. */
  manual?: boolean;
  reason?: string;
}

export interface AiResponse {
  mode: 'explain' | 'hint' | 'debug';
  summary: string;
  nextActions: string[];
  code: string | null;
  confidence: 'low' | 'medium' | 'high';
}

export interface QuizResponse {
  score: number;
  total: number;
  correct: boolean[];
}

export interface ReportOut {
  sessionId: string;
  labId: string;
  labTitle: string;
  state: string;
  totalTimeMs: number;
  steps: {
    id: string;
    title: string;
    status: string;
    attempts: number;
    timeMs: number;
  }[];
  conceptScore: number | null;
  conceptTotal: number | null;
}

/** Admin panel: a lab document stored in the database (§4.4 author flow). */
export interface AdminLabDoc {
  id: string;
  title: string;
  category: string;
  module: string;
  status: 'draft' | 'published' | string;
  sha256: string;
  updatedAt: string | null;
  updatedBy: string | null;
  latestVersion: string | null;
  publishedVersion: boolean;
  order?: number;
}

export interface AdminLabDetail {
  id: string;
  title: string;
  status: string;
  sha256: string;
  yaml: string;
  latestVersion: string | null;
  order?: number;
}

export interface AdminImportResult {
  id: string;
  title: string;
  status: string;
  steps: number;
  problems: string[];
  warnings: string[];
  assets: string[];
}

export interface AdminAsset {
  filename: string;
  contentType: string;
  url: string;
}

/** One lab produced by a GitHub repo import (or a dry-run report of it). */
export interface GitHubImportItem {
  id: string;
  title: string;
  source: string;
  kind?: string;
  ok: boolean;
  problems: string[];
  warnings: string[];
  images: string[];
  status?: string;
}

export interface GitHubImportResult {
  repo: string;
  ref: string;
  folder: string | null;
  dryRun: boolean;
  count: number;
  filesDownloaded?: number;
  imported: GitHubImportItem[];
  skipped: string[];
}

export interface AdminSaveResult {
  id: string;
  title: string;
  status: string;
  sha256: string;
  problems: string[];
  order?: number;
}

/** A module in the catalogue: the admin panel can open, rename, reorder and drop them. */
export interface AdminModule {
  id: string;
  title: string;
  category: string;
  order: number;
  labs: number;
}

/** Catalogue metadata for a lab — editable without touching its YAML. */
export interface AdminLabMeta {
  title?: string | null;
  category?: string | null;
  module?: string | null;
  level?: string | null;
  durationMin?: number | null;
  order?: number | null;
}
