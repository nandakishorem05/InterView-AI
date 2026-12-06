import React from 'react';
import { Link } from 'react-router-dom';
import { Bot, ChevronDown, Cpu, PlusCircle, ShieldCheck } from 'lucide-react';

export default function Navbar({ aiStatus, showAiPanel, onToggleAiPanel, onNewSession }) {
  const isReady = aiStatus?.ollama_reachable && aiStatus?.active_model;
  const isLocal =
    !aiStatus?.base_url ||
    aiStatus.base_url.includes('127.0.0.1') ||
    aiStatus.base_url.includes('localhost');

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
          <button
            type="button"
            onClick={onToggleAiPanel}
            title="Switch AI model or check status"
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium ring-1 transition ${
              isReady
                ? 'bg-emerald-50 text-emerald-800 ring-emerald-200 hover:bg-emerald-100'
                : 'bg-amber-50 text-amber-800 ring-amber-200 hover:bg-amber-100'
            }`}
          >
            <Cpu className="h-3.5 w-3.5" />
            <span className="hidden md:inline">
              {isReady
                ? `${isLocal ? 'Ollama' : 'AI'}: ${aiStatus.active_model}`
                : 'AI Setup Needed'}
            </span>
            <span className="md:hidden">{isReady ? 'AI Ready' : 'AI Offline'}</span>
            <ChevronDown
              className={`h-3 w-3 transition-transform ${showAiPanel ? 'rotate-180' : ''}`}
            />
          </button>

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
