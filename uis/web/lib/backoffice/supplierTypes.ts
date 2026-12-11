// Supplier directory types and label tables. Raw API codes are never rendered.
export type CountryCode = 'Spain' | 'USA';
export type SupplierStatus = 'active' | 'suspended';
export type SupplierCategory =
  | 'job_boards'
  | 'ats_software'
  | 'assessment_tools'
  | 'training_platforms'
  | 'payroll_and_hr_software'
  | 'video_interview'
  | 'background_check'
  | 'office_and_facilities'
  | 'it_and_software_licenses';

export interface Supplier {
  id: number;
  name: string;
  country: CountryCode;
  categories: SupplierCategory[];
  monthly_rate: number;
  currency: 'EUR' | 'USD';
  status: SupplierStatus;
  contract_renewal_date: string | null;
  contact_email: string | null;
  notes: string | null;
  updated_at: string;
}

export type NewSupplier = Omit<Supplier, 'id' | 'updated_at'>;

export const COUNTRY_LABELS: Record<CountryCode, string> = { Spain: 'Spain', USA: 'United States' };
export const CURRENCY_BY_COUNTRY: Record<CountryCode, 'EUR' | 'USD'> = { Spain: 'EUR', USA: 'USD' };
export const STATUS_LABELS: Record<SupplierStatus, string> = { active: 'Active', suspended: 'Suspended' };
export const CATEGORY_LABELS: Record<SupplierCategory, string> = {
  job_boards: 'Job boards',
  ats_software: 'ATS software',
  assessment_tools: 'Assessment tools',
  training_platforms: 'Training platforms',
  payroll_and_hr_software: 'Payroll & HR software',
  video_interview: 'Video interview',
  background_check: 'Background checks',
  office_and_facilities: 'Office & facilities',
  it_and_software_licenses: 'IT & software licenses',
};

export const COUNTRIES = Object.keys(COUNTRY_LABELS) as CountryCode[];
export const CATEGORIES = Object.keys(CATEGORY_LABELS) as SupplierCategory[];
