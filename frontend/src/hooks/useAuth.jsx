import { createContext, useContext, useMemo, useState } from "react";

// Temporary browser-only accounts. Replaced by FastAPI authentication in Phase 6/8.
const USERS_KEY = "plansmart_users";
const SESSION_KEY = "plansmart_session";

const read = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
};

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => read(SESSION_KEY, null));

  const startSession = (u) => {
    const session = { name: u.name, email: u.email };
    localStorage.setItem(SESSION_KEY, JSON.stringify(session));
    setUser(session);
  };

  const register = ({ name, email, password }) => {
    const users = read(USERS_KEY, []);
    const mail = email.trim().toLowerCase();
    if (users.some((u) => u.email === mail)) {
      return { ok: false, error: "An account with this email already exists. Sign in instead." };
    }
    const account = { name: name.trim(), email: mail, password };
    localStorage.setItem(USERS_KEY, JSON.stringify([...users, account]));
    startSession(account);
    return { ok: true };
  };

  const login = ({ email, password }) => {
    const account = read(USERS_KEY, []).find(
      (u) => u.email === email.trim().toLowerCase() && u.password === password
    );
    if (!account) return { ok: false, error: "Email or password is incorrect." };
    startSession(account);
    return { ok: true };
  };

  const logout = () => {
    localStorage.removeItem(SESSION_KEY);
    setUser(null);
  };

  const value = useMemo(() => ({ user, register, login, logout }), [user]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
