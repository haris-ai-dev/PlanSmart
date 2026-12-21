import { useEffect, useState } from "react";
import api from "./services/api";

function App() {
  const [message, setMessage] = useState("Connecting...");

  useEffect(() => {
    api
      .get("/health")
      .then((res) => setMessage(`${res.data.status} | ${res.data.database}`))
      .catch(() => setMessage("Backend not reachable"));
  }, []);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-100">
      <h1 className="text-4xl font-bold text-indigo-600">PlanSmart</h1>
      <p className="mt-4 text-slate-700">{message}</p>
    </div>
  );
}

export default App;