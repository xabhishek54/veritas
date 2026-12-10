import { apiFetch } from "./apiClient";
import type {
  CreateShockResponse,
  EvaluationSummaryResponse,
  ShockRunListResponse,
  ShockRunResponse,
  ShockScenarioDefinition,
} from "../types/api";

export function fetchShockScenarios(): Promise<ShockScenarioDefinition[]> {
  return apiFetch<ShockScenarioDefinition[]>("/shocks/scenarios");
}

export function fetchShockRuns(limit = 20): Promise<ShockRunListResponse> {
  return apiFetch<ShockRunListResponse>(`/shocks?limit=${limit}`);
}

export function startShockRun(payload: {
  research_run_id: string;
  scenario_id: string;
  custom_title?: string;
  custom_source_type?:
    | "MACRO_RELEASE"
    | "OFFICIAL_FILING"
    | "ESTABLISHED_NEWS"
    | "PUBLISHER"
    | "SOCIAL_POST"
    | "UNKNOWN";
  custom_content?: string;
  custom_is_market_wide?: boolean;
}): Promise<CreateShockResponse> {
  return apiFetch<CreateShockResponse>("/shocks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchShockRun(shockRunId: string): Promise<ShockRunResponse> {
  return apiFetch<ShockRunResponse>(`/shocks/${encodeURIComponent(shockRunId)}`);
}

export function fetchEvaluationSummary(): Promise<EvaluationSummaryResponse> {
  return apiFetch<EvaluationSummaryResponse>("/evaluations/summary");
}
