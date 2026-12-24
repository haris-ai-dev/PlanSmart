import { Navigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth.jsx";
import { ErrorState, Spinner } from "./ui.jsx";

export default function ProtectedRoute({ children }) {
  const { user, ready, bootError, retryBoot } = useAuth();
  if (!ready) return <Spinner label="Checking your session..." />;
  if (bootError) return <ErrorState title="Cannot connect" message={bootError} onRetry={retryBoot} />;
  return user ? children : <Navigate to="/login" replace />;
}
