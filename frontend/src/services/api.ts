import axios from 'axios';
import type { HealthResponse, PredictRequest, PredictResponse } from '../types/floodguard';

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim().replace(/\/+$/, '');

// Never bake a localhost URL into a production bundle.
export const API_BASE_URL =
  configuredApiUrl || (import.meta.env.DEV ? 'http://localhost:8000' : '');

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000, // Accommodates Render free-tier cold starts (30-60s)
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

function ensureApiConfigured(): void {
  if (!API_BASE_URL) {
    throw new Error(
      'Frontend API URL is not configured. Set the VITE_API_URL environment variable (e.g., https://floodguard-rtro.onrender.com) and redeploy.'
    );
  }
}

export function extractApiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (err.code === 'ECONNABORTED') {
      return `Request to ${API_BASE_URL} timed out. If the Render backend was sleeping, wait a moment and try again.`;
    }
    if (!err.response) {
      return `Unable to reach FloodGuard API at ${API_BASE_URL}. Verify the backend is online and CORS allows this origin.`;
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
  ensureApiConfigured();
  const res = await apiClient.get<HealthResponse>('/health');
  return res.data;
}

export async function submitPrediction(payload: PredictRequest): Promise<PredictResponse> {
  ensureApiConfigured();
  const res = await apiClient.post<PredictResponse>('/predict', payload);
  return res.data;
}
