export function isTokenExpired(token: string): boolean {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) {
      return true;
    }
    const base64Url = parts[1];
    if (!base64Url) return true;
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    );

    const { exp } = JSON.parse(jsonPayload);
    
    // Check if the token is expired
    // exp is in seconds, Date.now() is in milliseconds
    if (Date.now() >= exp * 1000) {
      return true;
    }
    
    return false;
  } catch (error) {
    // If decoding fails, assume the token is invalid/expired
    return true;
  }
}
