import React from 'react';
import { AlertTriangle, RefreshCw, Terminal } from 'lucide-react';

export default function OllamaStatusBanner({ aiStatus, loading, onRefresh }) {
  if (!aiStatus) return null;

  const isHealthy = aiStatus.ollama_reachable && aiStatus.active_model;
  if (isHealthy && aiStatus.status_code === 'READY') {
    return null;
  }

  return (
    <div className="mb-6 rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 text-amber-600 shrink-0" />
          <div>
            <h3 className="text-sm font-semibold">{aiStatus.message}</h3>
            {aiStatus.recovery_steps?.length > 0 && (
              <ul className="mt-2 space-y-1 text-xs text-amber-900">
                {aiStatus.recovery_steps.map((step, i) => (
                  <li key={i} className="flex items-center gap-1.5">
                    <Terminal className="h-3.5 w-3.5 shrink-0 text-amber-700" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Re-check AI
        </button>
      </div>
    </div>
  );
}
