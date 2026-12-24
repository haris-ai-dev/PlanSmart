import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "./index.css";
import App from "./App.jsx";
import { AuthProvider } from "./hooks/useAuth.jsx";
import { ToastProvider } from "./components/Toast.jsx";
import { StudyDataProvider } from "./hooks/useStudyData.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <StudyDataProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </StudyDataProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>
);
