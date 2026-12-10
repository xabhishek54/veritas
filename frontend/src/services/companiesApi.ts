import { apiFetch } from "./apiClient";
import type {
  CompanyAnalyticsResponse,
  CompanyDetail,
  CompanyListResponse,
  DatasetStatus,
  PassageDetailResponse,
  PassageListResponse,
  PriceSeriesResponse,
} from "../types/api";

export function fetchDatasetStatus(): Promise<DatasetStatus> {
  return apiFetch<DatasetStatus>("/dataset/status");
}

export function fetchCompanies(params?: {
  search?: string;
  limit?: number;
  offset?: number;
}): Promise<CompanyListResponse> {
  const query = new URLSearchParams();
  if (params?.search) query.set("search", params.search);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  const qs = query.toString();
  return apiFetch<CompanyListResponse>(`/companies${qs ? `?${qs}` : ""}`);
}

export function fetchCompanyDetail(companyCode: string): Promise<CompanyDetail> {
  return apiFetch<CompanyDetail>(`/companies/${encodeURIComponent(companyCode)}`);
}

export function fetchCompanyPrices(companyCode: string): Promise<PriceSeriesResponse> {
  return apiFetch<PriceSeriesResponse>(`/companies/${encodeURIComponent(companyCode)}/prices`);
}

export function fetchCompanyAnalytics(companyCode: string): Promise<CompanyAnalyticsResponse> {
  return apiFetch<CompanyAnalyticsResponse>(
    `/companies/${encodeURIComponent(companyCode)}/analytics`
  );
}

export function fetchPassages(params?: {
  company_code?: string;
  source_type?: string;
  q?: string;
  limit?: number;
  offset?: number;
}): Promise<PassageListResponse> {
  const query = new URLSearchParams();
  if (params?.company_code) query.set("company_code", params.company_code);
  if (params?.source_type) query.set("source_type", params.source_type);
  if (params?.q) query.set("q", params.q);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  const qs = query.toString();
  return apiFetch<PassageListResponse>(`/sources/passages${qs ? `?${qs}` : ""}`);
}

export function fetchPassageDetail(
  sourceId: string,
  passageId: string
): Promise<PassageDetailResponse> {
  return apiFetch<PassageDetailResponse>(
    `/sources/${encodeURIComponent(sourceId)}/passages/${encodeURIComponent(passageId)}`
  );
}
