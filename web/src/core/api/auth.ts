import { env } from "~/env";

const BASE_URL = env.NEXT_PUBLIC_API_URL;

const getHeaders = () => {
  const token = localStorage.getItem("token");
  return {
    "Authorization": `Bearer ${token}`,
    "Content-Type": "application/json",
  };
};

export const getMe = async () => {
  const response = await fetch(`${BASE_URL}/auth/me`, {
    headers: getHeaders(),
  });
  
  const newToken = response.headers.get("x-token");
  if (newToken) {
      localStorage.setItem("token", newToken);
  }

  if (!response.ok) throw new Error(await response.text());
  return response.json();
};

export const changePassword = async (oldPassword: string, newPassword: string) => {
  const response = await fetch(`${BASE_URL}/auth/change-password`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ old_password: oldPassword, new_password: newPassword }),
  });

  const newToken = response.headers.get("x-token");
  if (newToken) {
      localStorage.setItem("token", newToken);
  }

  if (!response.ok) throw new Error(await response.text());
  return response.json();
};
