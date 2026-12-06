import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, Check, ChevronDown, Cpu, PlusCircle, RefreshCw, ShieldCheck } from 'lucide-react';

export default function Navbar({
  aiStatus,
  aiLoading,
  selectedModel,
  onRefreshAi,
  onSelectModel,
  onNewSession,
}) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);

  const isReady = aiStatus?.ollama_reachable && aiStatus?.active_model;
  const isLocal =
    !aiStatus?.base_url ||
    aiStatus.base_url.includes('127.0.0.1') ||
    aiStatus.base_url.includes('localhost');
  const activeModel = selectedModel || aiStatus?.active_model;
  const models = aiStatus?.installed_models || (activeModel ? [activeModel] : []);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-3 py-2.5 sm:px-6 sm:py-3">
        <Link to="/" className="flex items-center gap-2.5 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm sm:h-10 sm:w-10">
            <Bot className="h-5 w-5 sm:h-6 sm:w-6" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="truncate text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                INTERVIEWMATE AI
              </span>
              <span className="hidden rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-200 sm:inline-flex items-center gap-1">
                <ShieldCheck className="h-3 w-3" /> {isLocal ? '100% Local' : 'Cloud AI'}
              </span>
            </div>
            <p className="hidden text-xs text-slate-500 sm:block">Your Personal AI Interview Coach</p>
          </div>
        </Link>

        <nav className="flex items-center gap-1.5 sm:gap-3">
          <div className="relative" ref={menuRef}>
            <button
              type="button"
              onClick={() => setOpen((prev) => !prev)}
              title="Select AI model"
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium ring-1 transition ${
                isReady
                  ? 'bg-emerald-50 text-emerald-800 ring-emerald-200 hover:bg-emerald-100'
                  : 'bg-amber-50 text-amber-800 ring-amber-200 hover:bg-amber-100'
              }`}
            >
              <Cpu className="h-3.5 w-3.5" />
              <span className="hidden md:inline">
                {isReady
                  ? `${isLocal ? 'Ollama' : 'AI'}: ${activeModel}`
                  : 'AI Setup Needed'}
              </span>
              <span className="md:hidden">{isReady ? 'AI Model' : 'AI Offline'}</span>
              <ChevronDown
                className={`h-3 w-3 transition-transform ${open ? 'rotate-180' : ''}`}
              />
            </button>

            {open && (
              <div className="absolute right-0 mt-2 w-64 rounded-xl border border-slate-200 bg-white p-2 shadow-lg z-50">
                <div className="mb-1.5 flex items-center justify-between border-b border-slate-100 px-2 pb-1.5">
                  <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    {isLocal ? 'Local Models' : 'Cloud AI Models'}
                  </span>
                  <button
                    type="button"
                    onClick={() => onRefreshAi()}
                    disabled={aiLoading}
                    className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-semibold text-brand-600 hover:bg-brand-50"
                  >
                    <RefreshCw className={`h-3 w-3 ${aiLoading ? 'animate-spin' : ''}`} />
                    Refresh
                  </button>
                </div>

                {models.length > 0 ? (
                  <ul className="max-h-56 space-y-0.5 overflow-y-auto">
                    {models.map((m) => {
                      const isSelected = m === activeModel;
                      return (
                        <li key={m}>
                          <button
                            type="button"
                            onClick={() => {
                              onSelectModel(m);
                              setOpen(false);
                            }}
                            className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs transition ${
                              isSelected
                                ? 'bg-emerald-50 font-semibold text-emerald-900'
                                : 'text-slate-700 hover:bg-slate-100'
                            }`}
                          >
                            <span className="truncate">{m}</span>
                            {isSelected && <Check className="h-3.5 w-3.5 shrink-0 text-emerald-600" />}
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                ) : (
                  <p className="px-2 py-2 text-xs text-slate-500">
                    {aiStatus?.message || 'No models available.'}
                  </p>
                )}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={onNewSession}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-1.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700"
          >
            <PlusCircle className="h-4 w-4" />
            <span>New Interview</span>
          </button>
        </nav>
      </div>
    </header>
  );
}
