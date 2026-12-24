import api, { AI_TIMEOUT } from "./api.js";

export const generatePlan = (data) => api.post("/study-plans/generate", data, { timeout: AI_TIMEOUT }).then((r) => r.data);
export const savePlan = (sessions) => api.post("/study-plans/save", { sessions }).then((r) => r.data);
