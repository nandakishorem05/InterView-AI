import React from 'react';
import { AlertTriangle, CheckCircle2, RefreshCw, Terminal, X } from 'lucide-react';

export default function OllamaStatusBanner({
  aiStatus,
  loading,
  showWhenReady = false,
  onClose,
  onRefresh,
  selectedModel,
  onSelectModel,
}) {
  if (!aiStatus) return null;

  const isHealthy = aiStatus.ollama_reachable && aiStatus.active_model;

  if (isHealthy && aiStatus.status_code === 'READY') {
    if (!showWhenReady) return null;
    return (
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-2.5 text-sm text-emerald-900">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
          <span>
            <strong>AI Engine Online:</strong> {aiStatus.message}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {aiStatus.installed_models?.length > 1 && (
            <select
              value={selectedModel || aiStatus.active_model}
              onChange={(e) => onSelectModel(e.target.value)}
              className="rounded-lg border border-emerald-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800"
            >
              {aiStatus.installed_models.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          )}
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-medium text-emerald-800 ring-1 ring-emerald-200 hover:bg-emerald-100"
          >
            <RefreshCw className={`h-3 w-3 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              title="Hide panel"
              className="rounded-lg p-1 text-emerald-700 hover:bg-emerald-100"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    );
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
          Re-check Local AI
        </button>
      </div>
    </div>
  );
}
