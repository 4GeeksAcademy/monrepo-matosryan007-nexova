// Shape of the API response (services/data-analysis-utility, AnalysisResult)
// plus the label tables: raw API codes are never shown to users.

export type RuleCode =
  | 'missing_client_company'
  | 'invalid_category'
  | 'invalid_description'
  | 'invalid_agent_id'
  | 'invalid_email'
  | 'closed_no_score'
  | 'score_out_of_range'
  | 'invalid_format'
  | 'duplicate_ticket_id';

export type CategoryCode = 'TECHNICAL' | 'BILLING' | 'ACCESS' | 'HR_QUERY' | 'COMPLAINT';
export type StatusCode = 'OPEN' | 'CLOSED' | 'DISCARDED';

export interface AnalysisResult {
  source_file: string;
  total_records: number;
  valid_records: number;
  invalid_records: number;
  invalid_by_rule: Record<RuleCode, number>;
  by_category: Record<CategoryCode, number>;
  by_status: Record<StatusCode, number>;
  closed_valid: number;
  scored_closed: number;
  average_score: number | null;
  score_counts: Record<string, number>;
}

// Same wording as the briefing's console report (field names kept as written).
export const RULE_LABELS: Record<RuleCode, string> = {
  missing_client_company: 'Missing client_company',
  invalid_category: 'Invalid or missing category',
  invalid_description: 'Empty or too short description',
  invalid_agent_id: 'Invalid or missing agent_id',
  invalid_email: 'Invalid or missing email',
  closed_no_score: 'Closed ticket, no score',
  score_out_of_range: 'Score out of range (1-5)',
  invalid_format: 'Invalid ticket_id, date or status',
  duplicate_ticket_id: 'Duplicate ticket_id',
};

// Always listed (as in the briefing); the other rules only appear when non-zero.
export const ALWAYS_SHOWN_RULES: RuleCode[] = [
  'missing_client_company',
  'invalid_category',
  'invalid_email',
  'closed_no_score',
];

// Friendly name plus the BRIEFING code, so nothing is shown that cannot be traced to the briefing.
export const CATEGORY_LABELS: Record<CategoryCode, string> = {
  TECHNICAL: 'Technical issue (TECHNICAL)',
  BILLING: 'Billing (BILLING)',
  ACCESS: 'Access (ACCESS)',
  HR_QUERY: 'HR query (HR_QUERY)',
  COMPLAINT: 'Complaint (COMPLAINT)',
};

export const STATUS_LABELS: Record<StatusCode, string> = {
  OPEN: 'Open (OPEN)',
  CLOSED: 'Closed (CLOSED)',
  DISCARDED: 'Discarded (DISCARDED)',
};

export const SCORE_LABELS: Record<string, string> = {
  '1': 'Very dissatisfied',
  '2': 'Dissatisfied',
  '3': 'Neutral',
  '4': 'Satisfied',
  '5': 'Very satisfied',
};
