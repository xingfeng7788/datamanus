export function getFullAssetUrl(path: string | undefined | null): string {
  if (!path) return "";
  if (path.startsWith("http") || path.startsWith("data:") || path.startsWith("blob:")) return path;

  // Robustly construct full URL
  let baseUrl = process.env.NEXT_PUBLIC_API_URL || "";
  // Strip trailing slash and optional /api suffix
  baseUrl = baseUrl.replace(/\/api\/?$/, "").replace(/\/$/, "");

  // Ensure path starts with /
  const safePath = path.startsWith("/") ? path : "/" + path;

  return `${baseUrl}${safePath}`;
}
