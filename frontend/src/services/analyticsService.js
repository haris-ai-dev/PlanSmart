import api, { AI_TIMEOUT } from "./api.js";
import { getErrorCode } from "./errors.js";

export const weekly = (weekOf) => api.get("/analytics/weekly", { params: { week_of: weekOf } }).then((r) => r.data);

/** Read-only: returns the stored AI report, or null when none exists yet. Never triggers an AI request. */
export async function storedFeedback(weekOf) {
  try {
    const res = await api.get("/feedback/weekly", { params: { week_of: weekOf, generate: false } });
    return res.data;
  } catch (err) {
    if (getErrorCode(err) === "FEEDBACK_NOT_GENERATED") return null;
    throw err;
  }
}

/** Generates (or regenerates) the weekly AI report. */
export const generateFeedback = (weekOf, refresh = false) =>
  api.get("/feedback/weekly", { params: { week_of: weekOf, refresh }, timeout: AI_TIMEOUT }).then((r) => r.data);
