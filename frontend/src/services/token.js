// Stores the JWT in localStorage so the session survives a page refresh.
// Trade-off: localStorage is readable by scripts on the page, so the app must never render untrusted HTML.
const KEY = "plansmart_token";

export const getToken = () => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
};
export const setToken = (token) => localStorage.setItem(KEY, token);
export const clearToken = () => {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
};
