import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import * as authService from "../services/authService.js";
import { clearToken, getToken, setToken } from "../services/token.js";
import { getErrorMessage, getErrorStatus } from "../services/errors.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(!getToken());
  const [bootError, setBootError] = useState(null);
  const [notice, setNotice] = useState(null);

  // Restore the session: validate the stored token with the backend.
  const boot = useCallback(() => {
    if (!getToken()) {
      setReady(true);
      return;
    }
    setBootError(null);
    authService
      .me()
      .then(setUser)
      .catch((err) => {
        if (getErrorStatus(err) === 401) clearToken();
        else setBootError(getErrorMessage(err));
      })
      .finally(() => setReady(true));
  }, []);

  useEffect(boot, [boot]);

  // Fired by the Axios client when the backend rejects the token (expired or invalid).
  useEffect(() => {
    const onExpired = () => {
      setUser(null);
      setNotice("Your session has expired. Please sign in again.");
    };
    window.addEventListener("plansmart:unauthorized", onExpired);
    return () => window.removeEventListener("plansmart:unauthorized", onExpired);
  }, []);

  const startSession = (res) => {
    setToken(res.access_token);
    setUser(res.user);
    setNotice(null);
  };

  const value = useMemo(
    () => ({
      user,
      ready,
      bootError,
      notice,
      retryBoot: boot,
      register: async (data) => startSession(await authService.register(data)),
      login: async (data) => startSession(await authService.login(data)),
      logout: async () => {
        try {
          await authService.logout();
        } catch {
          /* the token is discarded either way */
        }
        clearToken();
        setUser(null);
        setNotice(null);
      },
    }),
    [user, ready, bootError, notice, boot]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
