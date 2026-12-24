/** Turns any Axios error into a message that is safe and useful to show to the student. */
export function getErrorMessage(err, fallback = "Something went wrong. Please try again.") {
  if (err?.response) return err.response.data?.error?.message || fallback;
  if (err?.code === "ECONNABORTED") return "The server took too long to respond. Please try again.";
  if (err?.request) return "Cannot reach the PlanSmart server. Make sure the backend is running, then try again.";
  return fallback;
}

export const getErrorCode = (err) => err?.response?.data?.error?.code ?? null;
export const getErrorStatus = (err) => err?.response?.status ?? null;

/** Maps backend validation details ({field, message}) to form field keys. */
export function getFieldErrors(err, fieldMap = {}) {
  const out = {};
  const details = err?.response?.data?.error?.details;
  if (err?.response?.status === 422 && Array.isArray(details)) {
    for (const d of details) {
      const key = fieldMap[d.field];
      if (key && !out[key]) out[key] = d.message;
    }
  }
  return out;
}
