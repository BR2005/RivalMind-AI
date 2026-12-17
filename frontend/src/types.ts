export type Profile = Record<
  | "name"
  | "industry"
  | "website"
  | "description"
  | "products"
  | "customers"
  | "market"
  | "pricing"
  | "objectives"
  | "budget"
  | "competitors",
  string
> & { example?: boolean };
export type Source = {
  url: string;
  platform: string;
  status: string;
  detail: string;
  synthetic?: boolean;
  excerpt: string;
  title: string;
  published: string;
  verified: boolean;
  created: string;
  job_id: string;
  company_id: string;
};
export type Fact = {
  id: string;
  company_id: string;
  title: string;
  kind: string;
  category: string;
  quality: string;
  published: string;
  verified: boolean;
  sources: Source[];
  content_hash: string;
};
export type Analysis = {
  state: string;
  reason: string;
  lesson: string;
  product: string;
  company: string;
  issued: string;
  deadline: string;
  criteria: string;
  features: string[];
  customers: string;
  business_model: string;
  direction: string;
  evidence_ids: string[];
  contradictions: string[];
  strength: string;
  alternative: string;
  uncertainty: string;
  action: string;
  recalled: string[];
  engine: string;
  summary: string;
  memory: string;
};
export type Company = {
  id: string;
  name: string;
  website: string;
  description?: string;
  industry?: string;
  analysis?: Analysis;
  socials?: Record<string, string>;
  last_research?: string;
};
export type Forecast = Analysis & {
  id: string;
  company_id: string;
  status: string;
  observed: string;
  event_ids: string[];
  history?: { status: string; lesson: string; observed: string }[];
};
export type Metrics = Record<
  | "total"
  | "resolved"
  | "pending"
  | "incorrect"
  | "confirmed"
  | "partial"
  | "unresolved"
  | "review"
  | "precision"
  | "resolution"
  | "missed"
  | "lead",
  number | null
>;
export type Recommendation = {
  id: string;
  company_id: string;
  company: string;
  title: string;
  justification: string;
  action: string;
  effort: string;
  impact: string;
  risk: string;
  alternative: string;
  metric: string;
  review: string;
  evidence_ids: string[];
  feedback: string;
  threat: boolean;
};
export type Decision = {
  id: string;
  company_id: string;
  title: string;
  decision: string;
  reason: string;
  implementation: string;
  created: string;
  metric: string;
  feedback: string;
  recommendation_id: string;
};
export type Outcome = {
  id: string;
  decision_id: string;
  date_observed: string;
  baseline: number;
  updated: number;
  change: number | null;
  metric: string;
  feedback: string;
  factors: string;
};
export type Replay = {
  month: number;
  asof: string;
  mode: string;
  items: Fact[];
  current: Fact[];
  analysis: Analysis;
  log: Forecast[];
  recalled: string[];
  metrics: Metrics;
  ms: number;
  tokens: number | null;
  usd: number | null;
};
export type Usage = Record<
  | "searches"
  | "credits"
  | "input"
  | "output"
  | "memory"
  | "memory_tokens"
  | "hits"
  | "estimated_usd",
  number | null
>;
export type Report = {
  id: string;
  company: string;
  company_id: string;
  generated: string;
  start: string;
  end: string;
  mode: string;
  usage: Usage;
  events: Fact[];
  timeline: { month: string; count: number; summary: string }[];
  sections: Record<string, string[]>;
  sources: Source[];
  analysis: Analysis;
  forecasts: Forecast[];
  job_id: string;
};
export type Data = {
  profile: Profile;
  companies: Company[];
  status: {
    mode: string;
    demo: boolean;
    hindsight: string;
    tavily: string;
    groq: string;
    periods: string[];
  };
  events: Fact[];
  forecasts: Forecast[];
  metrics: Metrics;
  recommendations: Recommendation[];
  decisions: Decision[];
  outcomes: Outcome[];
  reports: Report[];
  sources: Source[];
  matrix: Record<string, Record<string, { state: string; id?: string }>>;
};
export type Job = {
  id: string;
  status: string;
  stage: string;
  created: string;
  finished: string;
  company_id: string;
  report_id?: string;
  steps?: { name: string; at: string }[];
  error: string;
  warnings?: string[];
  candidates?: { name: string; website: string }[];
  changes?: {
    previous: string;
    current: string;
    category: string;
    percentage: number | null;
    significance: string;
    url: string;
  }[];
};
export type Memory = {
  id: string;
  company_id: string;
  document: string;
  bank: string;
  operation: string;
  status: string;
  text: string;
  results: string[];
  ms: number;
  created: string;
  event_ids: string[];
};
