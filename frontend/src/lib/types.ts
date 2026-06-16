export type DocStatus = "processing" | "pending" | "published" | "rejected" | "failed";
export type Priority = "High" | "Medium" | "Low";

export interface DocumentItem {
  id: string;
  url: string;
  title: string;
  source_org: string;
  pub_type: string;
  date_published: string;
  month: string;
  quarter: string;
  primary_theme: string;
  sub_theme: string;
  key_summary: string;
  key_points: string[];
  affected_segments: string[];
  meaning: string;
  priority: Priority;
  signal: string;
  notes: string;
  status: DocStatus;
  error: string;
  approved_by: string;
  created_at: string;
  published_at: string | null;
}

export interface DocumentList {
  items: DocumentItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface CreateDocumentsResult {
  created: DocumentItem[];
  skipped: string[];
}

export interface TimelineDoc {
  id: string;
  title: string;
  source_org: string;
  sub_theme: string;
  affected_segments: string[];
  priority: Priority;
  key_summary: string;
  change: "new" | "continues";
  related_ids: string[];
}
export interface TimelineMonth { month: string; label: string; documents: TimelineDoc[]; }
export interface TimelineQuarter { quarter: string; months: TimelineMonth[]; }
export interface Timeline { quarters: TimelineQuarter[]; }

export interface Report {
  id: string;
  year: number;
  quarter: number;
  status: "generating" | "ready" | "failed";
  content_md: string;
  error: string;
  created_at: string;
}

export interface Deadline {
  date: string;
  label: string;
  document_id: string;
  document_title: string;
}
export interface SeriesPoint { name: string; count: number; }
export interface ActivityItem {
  id: string; title: string; source_org: string; status: DocStatus; created_at: string;
}
export interface Stats {
  total_documents: number;
  published: number;
  pending_review: number;
  processing: number;
  failed: number;
  themes_flagged: number;
  by_month: SeriesPoint[];
  by_segment: SeriesPoint[];
  upcoming_deadlines: Deadline[];
  recent_activity: ActivityItem[];
}

export interface Meta {
  segments: string[];
  themes: string[];
  sources: string[];
  priorities: string[];
  quarters: string[];
  statuses: string[];
}

export interface DocumentFilters {
  q?: string;
  regulator?: string;
  theme?: string;
  segment?: string;
  quarter?: string;
  status?: string;
  priority?: string;
}
