import { env } from "~/env";

const BASE_URL = env.NEXT_PUBLIC_API_URL;

const getHeaders = () => {
  const token = localStorage.getItem("token");
  return {
    "Authorization": `Bearer ${token}`,
    "Content-Type": "application/json",
  };
};

const handleResponse = async (response: Response) => {
  const newToken = response.headers.get("x-token");
  if (newToken) {
    localStorage.setItem("token", newToken);
  }

  if (response.status === 401) {
    localStorage.removeItem("token");
    window.location.href = "/login";
    throw new Error("Session expired. Please login again.");
  }
  if (!response.ok) throw new Error(await response.text());
  return response.json();
};

// ==================== Types ====================

export interface ModelProvider {
  id: number;
  name: string;
  provider_type: string;
  api_key?: string;
  api_secret?: string;
  base_url?: string;
  api_version?: string;
  extra_config?: Record<string, any>;
  description?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ModelConfig {
  id: number;
  name: string;
  model_type: string;
  provider_id: number;
  model_name: string;
  max_tokens?: number;
  max_input_tokens?: number;
  temperature?: string;
  embedding_dims?: number;
  voice_id?: string;
  cluster_id?: string;
  extra_params?: Record<string, any>;
  description?: string;
  is_active: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
  provider_name?: string;
  provider_type?: string;
}

export interface ModelTypeInfo {
  value: string;
  label: string;
  description: string;
}

export interface ProviderTypeInfo {
  value: string;
  label: string;
  description: string;
}

// ==================== Provider APIs ====================

export const getProviders = async (): Promise<ModelProvider[]> => {
  const response = await fetch(`${BASE_URL}/admin/models/providers`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const createProvider = async (data: Partial<ModelProvider>): Promise<ModelProvider> => {
  const response = await fetch(`${BASE_URL}/admin/models/providers`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const updateProvider = async (id: number, data: Partial<ModelProvider>): Promise<ModelProvider> => {
  const response = await fetch(`${BASE_URL}/admin/models/providers/${id}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const deleteProvider = async (id: number): Promise<{ message: string }> => {
  const response = await fetch(`${BASE_URL}/admin/models/providers/${id}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

// ==================== Model Config APIs ====================

export const getModelConfigs = async (modelType?: string): Promise<ModelConfig[]> => {
  let url = `${BASE_URL}/admin/models/configs`;
  if (modelType) {
    url += `?model_type=${modelType}`;
  }
  const response = await fetch(url, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const createModelConfig = async (data: Partial<ModelConfig>): Promise<ModelConfig> => {
  const response = await fetch(`${BASE_URL}/admin/models/configs`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const updateModelConfig = async (id: number, data: Partial<ModelConfig>): Promise<ModelConfig> => {
  const response = await fetch(`${BASE_URL}/admin/models/configs/${id}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const deleteModelConfig = async (id: number): Promise<{ message: string }> => {
  const response = await fetch(`${BASE_URL}/admin/models/configs/${id}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const activateModelConfig = async (id: number): Promise<{ message: string }> => {
  const response = await fetch(`${BASE_URL}/admin/models/configs/${id}/activate`, {
    method: "POST",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const testModelConfig = async (id: number): Promise<{ status: string; message: string; response?: string; dims?: number }> => {
  const response = await fetch(`${BASE_URL}/admin/models/configs/${id}/test`, {
    method: "POST",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

// ==================== Enum APIs ====================

export const getModelTypes = async (): Promise<ModelTypeInfo[]> => {
  const response = await fetch(`${BASE_URL}/admin/models/types`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getProviderTypes = async (): Promise<ProviderTypeInfo[]> => {
  const response = await fetch(`${BASE_URL}/admin/models/provider-types`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getActiveConfigs = async (): Promise<Record<string, { config_id: number; config_name: string; model_name: string; provider_name: string } | null>> => {
  const response = await fetch(`${BASE_URL}/admin/models/active-configs`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const clearModelCache = async (): Promise<{ message: string }> => {
  const response = await fetch(`${BASE_URL}/admin/models/clear-cache`, {
    method: "POST",
    headers: getHeaders(),
  });
  return handleResponse(response);
};
