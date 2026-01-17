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
  if (response.status === 401) {
    localStorage.removeItem("token");
    window.location.href = "/login";
    throw new Error("Session expired. Please login again.");
  }
  if (!response.ok) throw new Error(await response.text());
  return response.json();
};

export const getFileContent = async (path: string) => {
  // Remove full URL prefix if present
  let cleanPath = path;
  if (path.startsWith("http")) {
      const urlObj = new URL(path);
      // Assuming path part after domain matches what API expects
      // But actually, backend expects relative path or assets/uploads/...
      // The `getFullAssetUrl` prepends host.
      // If we have full URL, we need to extract the path.
      // Let's assume the path passed here is already relative or matches what getAssetContent expects.
      // However, MessageHistoryView passes the full URL.
      
      // If path has /assets/..., we want assets/...
      if (urlObj.pathname.includes("/assets/")) {
          cleanPath = urlObj.pathname.substring(urlObj.pathname.indexOf("assets/"));
      }
  }

  const response = await fetch(`${BASE_URL}/files/content/${cleanPath}`, {
    headers: getHeaders(),
  });
  return handleResponse(response);
};
