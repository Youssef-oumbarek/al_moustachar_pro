export type Language = 'ar' | 'fr';

export type UserRole = 'citoyen' | 'user' | 'juriste' | 'avocat' | 'admin';

export interface User {
  user_id: string;
  full_name?: string | null;
  email: string;
  role: UserRole;
  token: string;
}

export interface ChatMessage {
  incomplete?: boolean;
  id: string;
  sender: 'user' | 'assistant';
  content: string;
  sources?: string[];
  requires_human_review?: boolean;
  confidence?: number;
  timestamp: string;
  suggested_action?: string;
  suggested_action_label?: string;
}

export interface HeirShare {
  heir_title: string;
  relation: string;
  share_fraction: string;
  share_ratio: number;
  net_amount_mad: number;
  notes?: string;
}

export interface InheritanceResult {
  is_valid: boolean;
  gross_assets: number;
  debts: number;
  net_estate: number;
  problem_base: number;
  /** Localized case type: équitable/awl/radd or عدل/عول/رد */
  case_type: string;
  /** Stable machine-readable code: equitable, awl, radd */
  case_type_code: 'equitable' | 'awl' | 'radd';
  /** Localized full label of the case type */
  case_type_label: string;
  language: 'fr' | 'ar';
  validation_message?: string | null;
  heir_shares: HeirShare[];
  legal_references: string[];
  disclaimer: string;
}

export interface DocumentAnalysisReport {
  status?: string;
  requires_human_review?: boolean;
  document_id: string;
  filename: string;
  document_type: string;
  analysis: string;
  confidence: number;
  sources: string[];
}

export interface PendingReview {
  review_id: string;
  session_id: string;
  question: string;
  language: string;
  candidate_answer: string;
  confidence: number;
  created_at: string;
}

export interface MediationTrace {
  id: string;
  event: string;
  status: string;
  details?: string;
  created_at: string;
}

export interface MediationRecord {
  id: string;
  reference: string;
  mediator_name: string;
  mediator_institution?: string;
  party_one_name: string;
  party_two_name: string;
  dispute_category?: string;
  dispute_subject: string;
  mutual_concessions: string;
  amount?: number;
  payment_schedule?: string;
  language: string;
  status: string;
  created_at: string;
  updated_at: string;
  traces: MediationTrace[];
}

export interface MediationListItem {
  reference: string;
  mediator_name: string;
  party_one_name: string;
  party_two_name: string;
  dispute_subject: string;
  amount?: number;
  status: string;
  owner_user_id?: string;
  assigned_lawyer_id?: string;
  created_at: string;
}

export interface MediationCreationResponse {
  reference: string;
  status: string;
  message: string;
  created_at: string;
}

export interface EFilingListItem {
  reference: string;
  court_type: string;
  city: string;
  case_category: string;
  claim_subject: string;
  status: string;
  owner_user_id?: string;
  assigned_lawyer_id?: string;
  created_at: string;
}

export interface EFilingTrace {
  id: string;
  event: string;
  status: string;
  details?: string;
  created_at: string;
}

export interface EFilingAttachment {
  id: string;
  label: string;
  file_name?: string;
  file_size?: number;
  file_path?: string;
}

export interface EFilingRecord {
  id: string;
  reference: string;
  court_type: string;
  city: string;
  case_category: string;
  plaintiff_name: string;
  plaintiff_id?: string;
  plaintiff_address?: string;
  defendant_name: string;
  defendant_address?: string;
  claim_subject: string;
  claim_facts?: string;
  requested_amount?: number;
  language: string;
  status: string;
  owner_user_id?: string;
  assigned_lawyer_id?: string;
  created_at: string;
  updated_at: string;
  attachments: EFilingAttachment[];
  traces: EFilingTrace[];
}

export interface LawyerOption {
  user_id: string;
  email: string;
  role: string;
}
