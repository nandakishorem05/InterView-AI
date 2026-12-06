import React, { useState } from 'react';
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Code2,
  FolderGit2,
  Loader2,
  Play,
  Settings2,
  Sparkles,
  Target,
  XCircle,
} from 'lucide-react';
import { extractErrorMessage, interviewApi } from '../api/client';

const DEFAULT_CONFIG = {
  interview_type: 'Mixed',
  difficulty: 'Intermediate',
  total_questions: 10,
  duration_minutes: 20,
  interview_style: 'Professional',
};

export default function AnalysisStep({
  sessionId,
  selectedModel,
  parsedResume,
  parsedJd,
  compatibility,
  initialConfig,
  onStartInterview,
}) {
  const [config, setConfig] = useState(initialConfig || DEFAULT_CONFIG);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState(null);

  const handleStart = async () => {
    setError(null);
    setStarting(true);
    try {
      await interviewApi.configureInterview(sessionId, {
        ...config,
        total_questions: Number(config.total_questions),
        duration_minutes: Number(config.duration_minutes),
        model_name: selectedModel || null,
      });
      const state = await interviewApi.startInterview(sessionId);
      onStartInterview(state);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
          <p className="font-semibold">{error.message}</p>
          {error.recoverySteps?.length > 0 && (
            <ul className="mt-1 list-disc pl-4 text-xs">
              {error.recoverySteps.map((s, idx) => (
                <li key={idx}>{s}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* JOB COMPATIBILITY OVERVIEW */}
      {compatibility && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-600 text-white">
                <Target className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Job Compatibility Overview — {parsedJd?.job_title}
                </h2>
                <p className="text-xs text-slate-500">
                  Deterministic skill overlap & AI gap analysis for {parsedResume?.candidate_name || 'Candidate'}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 rounded-xl bg-brand-50 px-4 py-2 ring-1 ring-brand-200">
              <span className="text-xs font-semibold uppercase tracking-wide text-brand-700">
                Match Score
              </span>
              <span className="text-2xl font-extrabold text-brand-700">
                {compatibility.match_percentage}%
              </span>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-800">
                <CheckCircle2 className="h-4 w-4" /> Matching Skills ({compatibility.matching_skills?.length || 0})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {compatibility.matching_skills?.length ? (
                  compatibility.matching_skills.map((skill) => (
                    <span
                      key={skill}
                      className="rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-emerald-800 ring-1 ring-emerald-200"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500">No direct keyword overlaps detected.</span>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-amber-800">
                <XCircle className="h-4 w-4" /> Missing / Probe Skills ({compatibility.missing_skills?.length || 0})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {compatibility.missing_skills?.length ? (
                  compatibility.missing_skills.map((skill) => (
                    <span
                      key={skill}
                      className="rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-amber-200"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-emerald-700">All listed JD skills matched!</span>
                )}
              </div>
            </div>
          </div>

          {compatibility.struggle_areas?.length > 0 && (
            <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
              <h3 className="mb-1.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-700">
                <AlertTriangle className="h-4 w-4 text-amber-600" /> Focus Areas Likely to Be Probed
              </h3>
              <ul className="list-disc space-y-1 pl-5 text-xs text-slate-700">
                {compatibility.struggle_areas.map((area, i) => (
                  <li key={i}>{area}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}

      {/* RESUME ANALYSIS SUMMARY */}
      {parsedResume && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">Resume Analysis Summary</h2>
            {parsedResume.experience_duration && (
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
                Experience: {parsedResume.experience_duration}
              </span>
            )}
          </div>

          {parsedResume.summary && (
            <p className="text-sm leading-relaxed text-slate-600">{parsedResume.summary}</p>
          )}

          <div>
            <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
              <Code2 className="h-4 w-4 text-brand-600" /> Technical Skills Extracted
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {parsedResume.technical_skills?.map((skill) => (
                <span
                  key={skill}
                  className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-800"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>

          {parsedResume.projects?.length > 0 && (
            <div>
              <h3 className="mb-3 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
                <FolderGit2 className="h-4 w-4 text-brand-600" /> Extracted Projects (Deep-Dive Ready)
              </h3>
              <div className="grid gap-3 md:grid-cols-2">
                {parsedResume.projects.map((proj, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2"
                  >
                    <h4 className="font-bold text-slate-900">{proj.name}</h4>
                    {proj.problem_solved && (
                      <p className="text-xs text-slate-600">{proj.problem_solved}</p>
                    )}
                    <div className="flex flex-wrap gap-1">
                      {proj.technologies?.map((t) => (
                        <span
                          key={t}
                          className="rounded bg-white px-2 py-0.5 text-[11px] font-medium text-brand-700 ring-1 ring-brand-200"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                    {proj.technical_concepts?.length > 0 && (
                      <p className="text-[11px] text-slate-500">
                        <strong>Key Concepts:</strong> {proj.technical_concepts.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {(parsedResume.certifications?.length > 0 || parsedResume.education?.length > 0) && (
            <div className="grid gap-4 md:grid-cols-2 text-xs text-slate-700">
              {parsedResume.education?.length > 0 && (
                <div className="rounded-xl border border-slate-200 p-3.5">
                  <h4 className="mb-1.5 font-bold text-slate-900">Education</h4>
                  <ul className="space-y-1">
                    {parsedResume.education.map((ed, i) => (
                      <li key={i}>
                        <strong>{ed.degree}</strong> — {ed.institution}{' '}
                        {ed.year_or_duration ? `(${ed.year_or_duration})` : ''}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {parsedResume.certifications?.length > 0 && (
                <div className="rounded-xl border border-slate-200 p-3.5">
                  <h4 className="mb-1.5 flex items-center gap-1 font-bold text-slate-900">
                    <Award className="h-3.5 w-3.5 text-brand-600" /> Certifications
                  </h4>
                  <ul className="list-disc pl-4 space-y-0.5">
                    {parsedResume.certifications.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {/* STEP 5: INTERVIEW CONFIGURATION */}
      <section className="rounded-2xl border border-brand-200 bg-white p-6 shadow-sm">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <Settings2 className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Step 5: Configure Your Interview
              </h2>
              <p className="text-xs text-slate-500">
                Customize format or keep the recommended default settings
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setConfig(DEFAULT_CONFIG)}
            className="text-xs font-semibold text-brand-600 hover:text-brand-700"
          >
            Reset to Defaults
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Interview Type</label>
            <select
              value={config.interview_type}
              onChange={(e) => setConfig({ ...config, interview_type: e.target.value })}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value="Mixed">Mixed (Recommended)</option>
              <option value="Technical">Technical</option>
              <option value="HR">HR</option>
              <option value="Behavioural">Behavioural (STAR)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Difficulty</label>
            <select
              value={config.difficulty}
              onChange={(e) => setConfig({ ...config, difficulty: e.target.value })}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Questions</label>
            <select
              value={config.total_questions}
              onChange={(e) => setConfig({ ...config, total_questions: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value={5}>5 Questions (Quick)</option>
              <option value={10}>10 Questions (Standard)</option>
              <option value={15}>15 Questions (Deep)</option>
              <option value={20}>20 Questions (Full)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Duration (mins)</label>
            <select
              value={config.duration_minutes}
              onChange={(e) => setConfig({ ...config, duration_minutes: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value={10}>10 Minutes</option>
              <option value={20}>20 Minutes</option>
              <option value={30}>30 Minutes</option>
              <option value={45}>45 Minutes</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Interviewer Style</label>
            <select
              value={config.interview_style}
              onChange={(e) => setConfig({ ...config, interview_style: e.target.value })}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value="Friendly">Friendly & Encouraging</option>
              <option value="Professional">Professional & Balanced</option>
              <option value="Challenging">Challenging & Probing</option>
            </select>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
          <p className="flex items-center gap-1.5 text-xs text-slate-500">
            <Sparkles className="h-4 w-4 text-brand-500" />
            Questions adapt dynamically to your answers—expect natural follow-ups!
          </p>
          <button
            type="button"
            disabled={starting}
            onClick={handleStart}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-brand-700 disabled:opacity-60 sm:w-auto"
          >
            {starting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Starting Interview Session...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" /> Start Personalized Interview
              </>
            )}
          </button>
        </div>
      </section>
    </div>
  );
}
