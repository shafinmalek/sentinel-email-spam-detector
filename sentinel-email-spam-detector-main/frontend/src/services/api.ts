import type {
  PredictResponse,
  EvaluateResponse,
  DatasetSummary,
  RecordsResponse,
  ModelStatus,
  RetrainConfig,
} from '../types';

const API_BASE = '/api';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errorMessage = `HTTP Error ${res.status}`;
    try {
      const errorJson = await res.json();
      if (errorJson && errorJson.detail) {
        errorMessage = typeof errorJson.detail === 'string' ? errorJson.detail : JSON.stringify(errorJson.detail);
      }
    } catch {
      // Ignore parse failure, use fallback
    }
    throw new Error(errorMessage);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async getHealth(): Promise<{ status: string; service: string; version?: string; engine?: string; model_fitted: boolean }> {
    const res = await fetch(`${API_BASE}/health`);
    return handleResponse(res);
  },

  async predict(text: string): Promise<PredictResponse> {
    const res = await fetch(`${API_BASE}/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    return handleResponse<PredictResponse>(res);
  },

  async getEvaluation(): Promise<EvaluateResponse> {
    const res = await fetch(`${API_BASE}/evaluate`);
    return handleResponse<EvaluateResponse>(res);
  },

  async getDatasetSummary(): Promise<DatasetSummary> {
    const res = await fetch(`${API_BASE}/dataset/summary`);
    return handleResponse<DatasetSummary>(res);
  },

  async getRecords(params: {
    search?: string;
    label?: string;
    page?: number;
    pageSize?: number;
  }): Promise<RecordsResponse> {
    const query = new URLSearchParams();
    if (params.search) query.append('search', params.search);
    if (params.label && params.label !== 'all') query.append('label', params.label);
    if (params.page) query.append('page', params.page.toString());
    if (params.pageSize) query.append('page_size', params.pageSize.toString());

    const res = await fetch(`${API_BASE}/dataset/records?${query.toString()}`);
    return handleResponse<RecordsResponse>(res);
  },

  async getThreshold(): Promise<{ threshold: number; status: string }> {
    const res = await fetch(`${API_BASE}/model/threshold`);
    return handleResponse(res);
  },

  async setThreshold(threshold: number, adminKey: string): Promise<{ threshold: number; status: string }> {
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (adminKey) {
      headers['X-Admin-Key'] = adminKey;
    }
    const res = await fetch(`${API_BASE}/model/threshold`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ threshold }),
    });
    return handleResponse(res);
  },

  async uploadDataset(file: File, adminKey?: string): Promise<DatasetSummary> {
    const formData = new FormData();
    formData.append('file', file);
    const headers: Record<string, string> = {};
    if (adminKey) {
      headers['X-Admin-Key'] = adminKey;
    }

    const res = await fetch(`${API_BASE}/dataset/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });
    return handleResponse<DatasetSummary>(res);
  },

  async resetDataset(adminKey?: string): Promise<DatasetSummary> {
    const headers: Record<string, string> = {};
    if (adminKey) {
      headers['X-Admin-Key'] = adminKey;
    }
    const res = await fetch(`${API_BASE}/dataset/reset`, {
      method: 'POST',
      headers,
    });
    return handleResponse<DatasetSummary>(res);
  },

  async getModelStatus(): Promise<ModelStatus> {
    const res = await fetch(`${API_BASE}/model/status`);
    return handleResponse<ModelStatus>(res);
  },

  async retrainModel(config: RetrainConfig, adminKey?: string): Promise<EvaluateResponse> {
    const headers: Record<string, string> = { 'Content-Type': 'application/json' };
    if (adminKey) {
      headers['X-Admin-Key'] = adminKey;
    }
    const res = await fetch(`${API_BASE}/model/retrain`, {
      method: 'POST',
      headers,
      body: JSON.stringify(config),
    });
    return handleResponse<EvaluateResponse>(res);
  },
};
