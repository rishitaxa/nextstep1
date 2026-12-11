import axios from "axios";

// Use relative URL to go through Next.js rewrites in browser, or direct URL in SSR
const getBaseURL = () => {
  if (typeof window !== "undefined") {
    // In browser, use relative path to go through Next.js rewrites
    return "/api";
  }
  // In SSR, use direct backend URL
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
};

export const api = axios.create({
  baseURL: getBaseURL(),
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

// Update baseURL dynamically for SSR
if (typeof window === "undefined") {
  api.defaults.baseURL = getBaseURL();
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        await api.post("/auth/refresh");
        return api(originalRequest);
      } catch {
        // Refresh failed, redirect to login
        if (typeof window !== "undefined") {
          window.location.href = "/login";
        }
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  }
);