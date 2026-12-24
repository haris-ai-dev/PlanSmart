import axios from "axios";
import { clearToken, getToken } from "./token.js";

// Set VITE_API_BASE_URL in frontend/.env (see .env.example).
const baseURL = import.meta.env?.VITE_API_BASE_URL || "http://localhost:8000/api";

const api = axios.create({ baseURL, timeout: 20000 });

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// An expired or invalid token ends the session everywhere (login/register failures are not session errors).
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url ?? "";
    if (error.response?.status === 401 && !url.includes("/auth/login") && !url.includes("/auth/register")) {
      clearToken();
      if (typeof window !== "undefined") window.dispatchEvent(new Event("plansmart:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export const AI_TIMEOUT = 120000; // AI requests can take longer than normal calls

export default api;
