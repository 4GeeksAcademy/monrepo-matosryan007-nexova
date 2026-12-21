// Incident manager types and label tables (services/incident-manager/BRIEFING.md).
// Raw API codes are never rendered: always map through these tables.
export type IncidentCategory =
  | 'technical_failure'
  | 'process_error'
  | 'client_complaint'
  | 'candidate_issue'
  | 'staff_issue'
  | 'sla_breach'
  | 'data_quality'
  | 'other';
export type IncidentStatus = 'open' | 'in_progress' | 'resolved' | 'discarded';
export type IncidentOrigin = 'customer' | 'branch' | 'internal';
export type IncidentBranch = 'central' | 'valencia_operations' | 'miami_office' | 'remote';

export interface Incident {
  id: number;
  title: string;
  description: string;
  category: IncidentCategory;
  status: IncidentStatus;
  origin: IncidentOrigin;
  branch: IncidentBranch;
  /** uuid of the user who reported it (set by the server); null for imported history. */
  reported_by: string | null;
  created_at: string;
  updated_at: string;
}

/** Body of POST /api/incidents. A new incident starts open, or in progress if someone is already on it. */
export interface NewIncident {
  title: string;
  description: string;
  category: IncidentCategory;
  origin: IncidentOrigin;
  branch: IncidentBranch;
  status: 'open' | 'in_progress';
}

export interface IncidentFilters {
  status?: IncidentStatus;
  origin?: IncidentOrigin;
  branch?: IncidentBranch;
  category?: IncidentCategory;
}

export interface IncidentSummary {
  total: number;
  by_status: Record<IncidentStatus, number>;
  by_category: Record<IncidentCategory, number>;
  by_origin: Record<IncidentOrigin, number>;
  by_branch: Record<IncidentBranch, number>;
}

export const CATEGORY_LABELS: Record<IncidentCategory, string> = {
  technical_failure: 'Technical failure',
  process_error: 'Process error',
  client_complaint: 'Client complaint',
  candidate_issue: 'Candidate issue',
  staff_issue: 'Staff issue',
  sla_breach: 'SLA breach',
  data_quality: 'Data quality',
  other: 'Other',
};

/** What each category means at Nexova (shown as help text in the form). */
export const CATEGORY_HINTS: Record<IncidentCategory, string> = {
  technical_failure: 'System or tool failure (ATS, HubSpot, Zendesk, infrastructure).',
  process_error: 'Error in an operational process: selection, onboarding, training, billing.',
  client_complaint: 'Complaint or claim from a corporate client about the service.',
  candidate_issue: 'Issue reported by or related to a candidate in a selection process.',
  staff_issue: 'Internal HR incident: absence, conflict, accident, sick leave.',
  sla_breach: 'A committed SLA with a client was breached.',
  data_quality: 'Error or inconsistency in candidate, client or reporting data.',
  other: 'Anything that does not fit the categories above.',
};

export const STATUS_LABELS: Record<IncidentStatus, string> = {
  open: 'Open',
  in_progress: 'In progress',
  resolved: 'Resolved',
  discarded: 'Discarded',
};

export const ORIGIN_LABELS: Record<IncidentOrigin, string> = {
  customer: 'Customer',
  branch: 'Branch',
  internal: 'Internal',
};

export const ORIGIN_HINTS: Record<IncidentOrigin, string> = {
  customer: 'Reported by a corporate client (a company that contracts Nexova).',
  branch: 'Reported by staff at one of Nexova’s offices.',
  internal: 'Detected internally by technology, operations or leadership.',
};

export const BRANCH_LABELS: Record<IncidentBranch, string> = {
  central: 'Central — Valencia HQ',
  valencia_operations: 'Valencia — Operations',
  miami_office: 'Miami Office',
  remote: 'Remote (no fixed office)',
};

export const CATEGORIES = Object.keys(CATEGORY_LABELS) as IncidentCategory[];
export const STATUSES = Object.keys(STATUS_LABELS) as IncidentStatus[];
export const ORIGINS = Object.keys(ORIGIN_LABELS) as IncidentOrigin[];
export const BRANCHES = Object.keys(BRANCH_LABELS) as IncidentBranch[];

/** Lifecycle: resolved and discarded are final. */
export const NEXT_STATUSES: Record<IncidentStatus, IncidentStatus[]> = {
  open: ['in_progress', 'discarded'],
  in_progress: ['resolved', 'discarded'],
  resolved: [],
  discarded: [],
};
