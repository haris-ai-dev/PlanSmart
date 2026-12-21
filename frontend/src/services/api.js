import axios from "axios";

// All backend calls go through this instance (connected in Phase 8).
const api = axios.create({
  baseURL: "http://localhost:8000/api",
});

export default api;
