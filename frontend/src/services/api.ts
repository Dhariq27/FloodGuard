import axios from 'axios';
import type { HealthResponse, PredictRequest, PredictResponse } from '../types/floodguard';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

export function extractApiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) {
      return `Unable to reach FloodGuard API at ${API_BASE_URL}. Ensure the FastAPI server is running.`;
    }
    const detail = err.response.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item: { loc?: Array<string | number>; msg?: string }) =>
          item.loc ? `${item.loc.slice(1).join('.')}: ${item.msg}` : item.msg || 'Validation error'
        )
        .join('; ');
    }
    return `Server returned HTTP ${err.response.status}.`;
  }
  if (err instanceof Error) return err.message;
  return 'An unexpected error occurred while calling the FloodGuard API.';
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await apiClient.get<HealthResponse>('/health');
  return res.data;
}

export async function submitPrediction(payload: PredictRequest): Promise<PredictResponse> {
  const res = await apiClient.post<PredictResponse>('/predict', payload);
  return res.data;
}
