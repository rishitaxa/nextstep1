export interface User {
  id: string;
  email: string;
  email_verified: boolean;
  created_at: string;
}

export interface Profile {
  user_id: string;
  desired_roles: string[];
  skills: string[];
  graduation_year: number | null;
  years_experience: number | null;
  employment_types: string[];
  preferred_locations: string[];
  remote_ok: boolean;
  notify_email: boolean;
  notify_frequency: "instant" | "daily" | "weekly";
  timezone: string;
  min_match_score: number;
  resume_text: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobResponse {
  id: string;
  source_id: string;
  external_id: string;
  canonical_hash: string;
  title: string;
  title_normalized: string;
  company: string;
  description: string;
  city: string | null;
  country: string | null;
  remote_type: "remote" | "hybrid" | "onsite";
  employment_type: "internship" | "full_time" | "contract" | "part_time";
  seniority: string | null;
  min_years: number | null;
  max_years: number | null;
  grad_year_min: number | null;
  grad_year_max: number | null;
  required_skills: string[];
  preferred_skills: string[];
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  apply_url: string;
  posted_at: string | null;
  first_seen_at: string;
  last_seen_at: string;
  is_active: boolean;
}

export interface JobDetailResponse extends JobResponse {
  breakdown?: Record<string, number>;
  reason?: string;
  missing_skills: string[];
  match_score?: number;
}

export interface MatchResponse {
  id: string;
  user_id: string;
  job_id: string;
  score: number;
  breakdown: Record<string, number>;
  reason: string | null;
  missing_skills: string[];
  created_at: string;
  job?: JobDetailResponse;
}

export interface FeedbackResponse {
  id: string;
  user_id: string;
  job_id: string;
  action: "saved" | "hidden" | "applied" | "clicked";
  created_at: string;
}

export interface NotificationResponse {
  id: string;
  user_id: string;
  job_id: string;
  channel: "email" | "in_app";
  status: "pending" | "sent" | "read" | "failed";
  sent_at: string | null;
  created_at: string;
  job?: JobResponse;
}

export interface SkillResponse {
  id: string;
  name: string;
  aliases: string[];
}

export interface CursorPage<T> {
  items: T[];
  next_cursor: string | null;
  has_more: boolean;
}

export interface JobSearchParams {
  q?: string;
  location?: string;
  remote_type?: "remote" | "hybrid" | "onsite";
  employment_type?: "internship" | "full_time" | "contract" | "part_time";
  seniority?: string;
  min_salary?: number;
  max_salary?: number;
  skills?: string[];
  company?: string;
  min_match_score?: number;
  limit?: number;
  cursor?: string;
}

export interface ProfileUpdate {
  desired_roles?: string[];
  skills?: string[];
  graduation_year?: number | null;
  years_experience?: number | null;
  employment_types?: string[];
  preferred_locations?: string[];
  remote_ok?: boolean;
  notify_email?: boolean;
  notify_frequency?: "instant" | "daily" | "weekly";
  timezone?: string;
  min_match_score?: number;
  resume_text?: string;
}

export interface SourceResponse {
  id: string;
  connector_class: string;
  company_name: string | null;
  config: Record<string, unknown>;
  enabled: boolean;
  legal_basis: string;
  last_run_at: string | null;
  last_status: string | null;
  created_at: string;
  updated_at: string;
}