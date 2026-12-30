import { useEffect, useState } from "react";

type ApiStatus = "checking" | "connected" | "unavailable";

const statusText: Record<ApiStatus, string> = {
  checking: "Checking the API...",
  connected: "API connected",
  unavailable: "The API isn't responding. Is the backend running?",
};

const statusDot: Record<ApiStatus, string> = {
  checking: "bg-pending",
  connected: "bg-approved",
  unavailable: "bg-rejected",
};

export function App() {
  const [status, setStatus] = useState<ApiStatus>("checking");

  useEffect(() => {
    const controller = new AbortController();

    fetch("/api/health", { signal: controller.signal })
      .then((response) => setStatus(response.ok ? "connected" : "unavailable"))
      .catch(() => {
        if (!controller.signal.aborted) setStatus("unavailable");
      });

    return () => controller.abort();
  }, []);

  return (
    <main className="mx-auto max-w-xl px-6 py-24">
      <h1 className="text-3xl font-medium">HR Assistant</h1>
      <p role="status" className="mt-4 flex items-center gap-2 text-ink-secondary">
        <span aria-hidden="true" className={`size-2 rounded-full ${statusDot[status]}`} />
        {statusText[status]}
      </p>
    </main>
  );
}
