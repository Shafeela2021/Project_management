const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  (typeof window !== "undefined" ? "" : "http://localhost:8000");

export const apiUrl = (path: string) => `${API_BASE_URL}${path}`;
