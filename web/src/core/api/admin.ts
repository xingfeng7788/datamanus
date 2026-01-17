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

export const getUsers = async () => {
  const response = await fetch(`${BASE_URL}/admin/users`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const createUser = async (data: any) => {
  const response = await fetch(`${BASE_URL}/admin/users`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const updateUser = async (id: number, data: any) => {
  const response = await fetch(`${BASE_URL}/admin/users/${id}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const deleteUser = async (id: number) => {
  const response = await fetch(`${BASE_URL}/admin/users/${id}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getDatabaseConfigs = async () => {
  const response = await fetch(`${BASE_URL}/admin/database-configs`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const createDatabaseConfig = async (data: any) => {
  const response = await fetch(`${BASE_URL}/admin/database-configs`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const updateDatabaseConfig = async (id: number, data: any) => {
  const response = await fetch(`${BASE_URL}/admin/database-configs/${id}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const deleteDatabaseConfig = async (id: number) => {
  const response = await fetch(`${BASE_URL}/admin/database-configs/${id}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const testDatabaseConfig = async (data: any) => {
  const response = await fetch(`${BASE_URL}/admin/database-configs/test`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const getDatabaseTables = async (id: number) => {
  const response = await fetch(`${BASE_URL}/admin/database-configs/${id}/tables`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getAssets = async () => {
  const response = await fetch(`${BASE_URL}/admin/assets`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const uploadAsset = async (file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  
  const token = localStorage.getItem("token");
  const response = await fetch(`${BASE_URL}/admin/assets`, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${token}`,
    },
    body: formData,
  });
  return handleResponse(response);
};

export const deleteAsset = async (path: string) => {
  const response = await fetch(`${BASE_URL}/admin/assets/${path}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getAssetContent = async (path: string) => {
    const response = await fetch(`${BASE_URL}/admin/assets/content/${path}`, {
      headers: getHeaders(),
    });
    return handleResponse(response);
  };

// Knowledge Graph API
export const getKnowledgeGraphs = async () => {
  const response = await fetch(`${BASE_URL}/admin/knowledge-graphs`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const createKnowledgeGraph = async (data: any) => {
  const response = await fetch(`${BASE_URL}/ingest/metadata`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const appendKnowledgeGraph = async (data: any) => {
  const response = await fetch(`${BASE_URL}/ingest/append`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const updateKnowledgeGraph = async (id: number, data: any) => {
  const response = await fetch(`${BASE_URL}/admin/knowledge-graphs/${id}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify(data),
  });
  return handleResponse(response);
};

export const deleteKnowledgeGraph = async (id: number) => {
  const response = await fetch(`${BASE_URL}/admin/knowledge-graphs/${id}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const getGraphData = async (id: number, nodeId?: string, mode?: "init" | "expand" | "focus" | "search") => {
  let url = `${BASE_URL}/admin/knowledge-graphs/${id}/graph`;
  if (nodeId && mode) {
    url += `?node_id=${encodeURIComponent(nodeId)}&mode=${mode}`;
  }
  const response = await fetch(url, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

// System Settings API
export const getSystemSettings = async () => {
  const response = await fetch(`${BASE_URL}/system/settings`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};

export const updateSystemSetting = async (key: string, value: string) => {
  const response = await fetch(`${BASE_URL}/system/settings/${key}`, {
    method: "PUT",
    headers: getHeaders(),
    body: JSON.stringify({ value }),
  });
  return handleResponse(response);
};

export const getPublicConfig = async () => {
  const response = await fetch(`${BASE_URL}/system/config`);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
};