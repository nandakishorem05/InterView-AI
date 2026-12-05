import React from 'react';
import { Check } from 'lucide-react';

const STEPS = [
  { id: 1, label: 'Upload Resume & JD' },
  { id: 2, label: 'Resume & Match Analysis' },
  { id: 3, label: 'Live AI Interview' },
  { id: 4, label: 'Final Report' },
];

export default function StepIndicator({ currentStep, maxReachedStep, onStepClick }) {
  return (
    <div className="mb-6 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm sm:px-6">
      <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {STEPS.map((step) => {
          const isCurrent = step.id === currentStep;
          const isCompleted = step.id < currentStep;
          const clickable = step.id <= maxReachedStep;

          return (
            <li key={step.id}>
              <button
                type="button"
                disabled={!clickable}
                onClick={() => clickable && onStepClick(step.id)}
                className={`flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left transition ${
                  isCurrent
                    ? 'bg-brand-50 text-brand-700 ring-1 ring-brand-200'
                    : isCompleted
                    ? 'text-slate-800 hover:bg-slate-50'
                    : clickable
                    ? 'text-slate-600 hover:bg-slate-50'
                    : 'cursor-not-allowed text-slate-400'
                }`}
              >
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                    isCompleted
                      ? 'bg-emerald-600 text-white'
                      : isCurrent
                      ? 'bg-brand-600 text-white'
                      : 'bg-slate-200 text-slate-600'
                  }`}
                >
                  {isCompleted ? <Check className="h-3.5 w-3.5" /> : step.id}
                </span>
                <span className="truncate text-xs font-semibold sm:text-sm">{step.label}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
