export interface DatasetStatus {
  has_dataset: boolean;
  dataset_version: string | null;
  cutoff_at: string | null;
  is_synthetic: boolean;
  company_count: number;
  price_observation_count: number;
  quarantined_count: number;
  llm_provider: string;
  warnings: string[];
}

export interface CompanySummary {
  company_code: string;
  sector: string | null;
  price_count: number;
  latest_observed_at: string | null;
}

export interface CompanyListResponse {
  items: CompanySummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface DataCoverage {
  price_observations: number;
  earliest_price_at: string | null;
  latest_price_at: string | null;
  excluded_post_cutoff_prices: number;
  documents_count: number;
  financial_facts_count: number;
  news_items_count: number;
}

export interface CompanyDetail {
  company_code: string;
  sector: string | null;
  metadata: Record<string, unknown>;
  dataset_version: string;
  is_synthetic: boolean;
  cutoff_at: string | null;
  coverage: DataCoverage;
}

export interface PriceSeriesPoint {
  observed_at: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number;
  volume: number | null;
}

export interface PriceSeriesResponse {
  company_code: string;
  dataset_version: string;
  cutoff_at: string | null;
  interval: string;
  is_synthetic: boolean;
  points: PriceSeriesPoint[];
}

export interface ApiErrorEnvelope {
  error?: {
    code: string;
    message: string;
    request_id: string;
  };
}
