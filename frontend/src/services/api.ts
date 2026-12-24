import type {
  AnalysisRecord,
  BatchResponse,
  DashboardData,
  DatasetInsights,
  FeatureImportanceResponse,
  FeatureSchemaResponse,
  HistoryResponse,
  ModelComparisonRow,
  ModelInfo,
  ModelMetrics,
  TreatmentRecommendation,
} from '../types/api';

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) || '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: options?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // keep default
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; model_loaded: boolean; model_version: string | null }>('/health'),
  getFeatures: () => request<FeatureSchemaResponse>('/features'),
  getDashboard: () => request<DashboardData>('/dashboard'),
  predict: (payload: Record<string, number | string | undefined>) =>
    request<AnalysisRecord>('/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  predictBatch: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<BatchResponse>('/predict/batch', {
      method: 'POST',
      body: form,
    });
  },
  getRecommendations: (payload: {
    quality_category: string;
    BOD: number;
    COD: number;
    Ammonia: number;
    Nitrate_TN: number;
    DO_mg_L: number;
    COD_BOD_ratio?: number;
  }) =>
    request<TreatmentRecommendation>('/recommendations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getModelMetrics: () => request<ModelMetrics>('/model/metrics'),
  getModelImportance: () => request<FeatureImportanceResponse>('/model/importance'),
  getModelComparison: () => request<ModelComparisonRow[]>('/model/comparison'),
  getModelInfo: () => request<ModelInfo>('/model/info'),
  getDatasetInsights: () => request<DatasetInsights>('/dataset/insights'),
  getHistory: (params: {
    page?: number;
    page_size?: number;
    search?: string;
    category?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params.page) qs.set('page', String(params.page));
    if (params.page_size) qs.set('page_size', String(params.page_size));
    if (params.search) qs.set('search', params.search);
    if (params.category) qs.set('category', params.category);
    if (params.date_from) qs.set('date_from', params.date_from);
    if (params.date_to) qs.set('date_to', params.date_to);
    return request<HistoryResponse>(`/history?${qs.toString()}`);
  },
  getHistoryRecord: (id: string) => request<AnalysisRecord>(`/history/${id}`),
  deleteHistoryRecord: (id: string) =>
    request<{ message: string; deleted_count: number }>(`/history/${id}`, { method: 'DELETE' }),
  bulkDeleteHistory: (ids: string[]) =>
    request<{ message: string; deleted_count: number }>('/history/bulk-delete', {
      method: 'POST',
      body: JSON.stringify({ ids }),
    }),
  exportHistoryUrl: (params?: { category?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.category) qs.set('category', params.category);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return `${API_BASE}/history/export${suffix}`;
  },
  reportPdfUrl: (id: string) => `${API_BASE}/reports/${id}`,
  templateCsvUrl: () => `${API_BASE}/template/csv`,
  chartImageUrl: (filename: string) => `${API_BASE}/dataset/charts/${filename}`,
};
