import React, { useState } from 'react';
import {
  AlertTriangle,
  Award,
  BookOpen,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  ExternalLink,
  Globe,
  RotateCcw,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { interviewApi } from '../api/client';

function getPerformanceTier(score) {
  if (score >= 85) return { label: 'Interview Ready', color: 'bg-emerald-100 text-emerald-800 ring-emerald-200' };
  if (score >= 70) return { label: 'Strong Potential', color: 'bg-brand-100 text-brand-800 ring-brand-200' };
  if (score >= 50) return { label: 'Developing', color: 'bg-amber-100 text-amber-800 ring-amber-200' };
  return { label: 'Needs Foundation Prep', color: 'bg-rose-100 text-rose-800 ring-rose-200' };
}

function getScorePillClass(score10) {
  if (score10 >= 7.5) return 'bg-emerald-100 text-emerald-800 ring-1 ring-emerald-200';
  if (score10 >= 5.0) return 'bg-amber-100 text-amber-800 ring-1 ring-amber-200';
  return 'bg-rose-100 text-rose-800 ring-1 ring-rose-200';
}

export default function ReportView({ report, onStartNew }) {
  const [copiedPortfolio, setCopiedPortfolio] = useState(false);

  if (!report) return null;

  const competencyData = [
    { metric: 'Technical', score: report.technical_knowledge_score },
    { metric: 'Communication', score: report.communication_score },
    { metric: 'Problem Solving', score: report.problem_solving_score },
    { metric: 'Resume Projects', score: report.resume_project_score },
    { metric: 'JD Relevance', score: report.jd_relevance_score },
    { metric: 'HR / Behavioural', score: report.hr_behavioural_score },
  ];

  const sortedByScore = [...competencyData].sort((a, b) => b.score - a.score);
  const strongest = sortedByScore[0];
  const focusNext = sortedByScore[sortedByScore.length - 1];
  const tier = getPerformanceTier(report.overall_score);

  const handleCopyPortfolio = async () => {
    try {
      await navigator.clipboard.writeText('https://nandakishorem.vercel.app/');
      setCopiedPortfolio(true);
      setTimeout(() => setCopiedPortfolio(false), 2200);
    } catch {
      // ignore clipboard restrictions
    }
  };

  return (
    <div className="space-y-6">
      {/* PRACTICE ASSESSMENT DISCLAIMER */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <p>{report.disclaimer}</p>
      </div>

      {/* HEADER & OVERALL SCORE */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
                Final Practice Evaluation Report
              </span>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ring-1 ${tier.color}`}>
                {tier.label}
              </span>
            </div>
            <h1 className="mt-1 text-xl font-extrabold text-slate-900 sm:text-2xl">
              {report.candidate_name} — {report.target_job_title}
            </h1>
            <p className="mt-1 text-xs text-slate-500">
              Date: {report.interview_date} • Duration: {report.interview_duration} • Answered:{' '}
              {report.questions_answered} / {report.total_questions}
            </p>
          </div>

          <div className="flex w-full flex-wrap items-center gap-3 sm:w-auto">
            <div className="w-full rounded-2xl bg-brand-50 px-5 py-3 text-center ring-1 ring-brand-200 sm:w-auto">
              <div className="text-[11px] font-bold uppercase text-brand-700">Overall Score</div>
              <div className="text-3xl font-black text-brand-700">
                {report.overall_score}
                <span className="text-base font-semibold text-brand-500">/100</span>
              </div>
            </div>

            <a
              href={interviewApi.getReportPdfUrl(report.session_id)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-slate-800 sm:w-auto"
            >
              <Download className="h-4 w-4" /> Download PDF Report
            </a>

            <button
              type="button"
              onClick={onStartNew}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 sm:w-auto"
            >
              <RotateCcw className="h-4 w-4" /> New Practice
            </button>
          </div>
        </div>

        {/* HIGHLIGHTS KPI STRIP */}
        <div className="mt-5 grid grid-cols-2 gap-3 border-t border-slate-100 pt-5 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-slate-500">
              <Award className="h-3.5 w-3.5 text-emerald-600" /> Strongest Skill
            </div>
            <p className="mt-1 text-sm font-bold text-slate-900">{strongest?.metric}</p>
            <p className="text-xs font-semibold text-emerald-700">{strongest?.score} / 100</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-slate-500">
              <Target className="h-3.5 w-3.5 text-amber-600" /> Focus Next
            </div>
            <p className="mt-1 text-sm font-bold text-slate-900">{focusNext?.metric}</p>
            <p className="text-xs font-semibold text-amber-700">{focusNext?.score} / 100</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-slate-500">
              <TrendingUp className="h-3.5 w-3.5 text-brand-600" /> Technical Depth
            </div>
            <p className="mt-1 text-sm font-bold text-slate-900">{report.technical_knowledge_score} / 100</p>
            <p className="text-xs text-slate-500">Problem solving: {report.problem_solving_score}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-slate-500">
              <CheckCircle2 className="h-3.5 w-3.5 text-indigo-600" /> Completion
            </div>
            <p className="mt-1 text-sm font-bold text-slate-900">
              {report.questions_answered} of {report.total_questions} Qs
            </p>
            <p className="text-xs text-slate-500">Duration: {report.interview_duration}</p>
          </div>
        </div>
      </section>

      {/* VISUAL CHARTS */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <h2 className="mb-4 text-sm font-bold text-slate-900">Competency Radar</h2>
          <div className="h-64 w-full sm:h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={competencyData}>
                <PolarGrid />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Radar
                  name="Score"
                  dataKey="score"
                  stroke="#4f46e5"
                  fill="#4f46e5"
                  fillOpacity={0.28}
                />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <h2 className="mb-4 text-sm font-bold text-slate-900">Score Breakdown (/100)</h2>
          <div className="h-64 w-full sm:h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={competencyData} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="metric" width={105} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="score" fill="#4f46e5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* READINESS & FEEDBACK */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3 sm:p-6">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <TrendingUp className="h-5 w-5 text-brand-600" /> Hiring-Readiness Assessment
          </h2>
          <p className="rounded-xl bg-brand-50 p-3.5 text-sm font-semibold text-brand-900 ring-1 ring-brand-200">
            {report.hiring_readiness_assessment}
          </p>
          <h3 className="pt-2 text-sm font-bold text-slate-900">Final Interviewer Feedback</h3>
          <p className="text-sm leading-relaxed text-slate-600">{report.final_interviewer_feedback}</p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4 sm:p-6">
          <div>
            <h2 className="mb-2 flex items-center gap-2 text-base font-bold text-slate-900">
              <Sparkles className="h-5 w-5 text-amber-500" /> Weak Areas &amp; Study Topics
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {report.weak_technical_areas?.map((w, i) => (
                <span
                  key={i}
                  className="rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800 ring-1 ring-amber-200"
                >
                  {w}
                </span>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
              Topics to Study Next
            </h3>
            <ul className="list-disc space-y-1 pl-5 text-xs text-slate-700">
              {report.topics_to_study?.map((t, i) => (
                <li key={i}>{t}</li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      {/* LEARNING RESOURCES */}
      {report.recommended_learning_resources?.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
            <BookOpen className="h-5 w-5 text-brand-600" /> Recommended Learning Resources
          </h2>
          <div className="grid gap-3 md:grid-cols-3">
            {report.recommended_learning_resources.map((res, i) => (
              <div key={i} className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-1.5">
                <div className="font-bold text-sm text-slate-900">{res.topic}</div>
                <p className="text-xs text-slate-600">{res.why_important}</p>
                <p className="flex items-center gap-1 pt-1 text-xs font-semibold text-brand-700">
                  <ExternalLink className="h-3.5 w-3.5 shrink-0" /> {res.recommended_resource}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* QUESTION BY QUESTION EVALUATION */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4 sm:p-6">
        <h2 className="text-base font-bold text-slate-900">Question-by-Question Evaluation</h2>
        <div className="space-y-4">
          {report.question_evaluations?.map((q) => (
            <div
              key={q.question_number}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
                  <span className="rounded-lg bg-slate-900 px-2.5 py-0.5 text-white">
                    Q{q.question_number}
                  </span>
                  <span className="rounded-lg bg-white px-2.5 py-0.5 text-slate-700 ring-1 ring-slate-200">
                    {q.is_follow_up ? 'Follow-Up' : q.question_type}
                  </span>
                  <span className="text-slate-600">{q.topic}</span>
                </div>
                <span className={`rounded-full px-3 py-0.5 text-xs font-extrabold ${getScorePillClass(q.score)}`}>
                  Score: {q.score} / 10
                </span>
              </div>

              <p className="text-sm font-semibold text-slate-900">{q.question}</p>
              <div className="rounded-lg bg-white p-3 text-xs text-slate-700 ring-1 ring-slate-200">
                <strong>Your Answer:</strong> {q.candidate_answer}
              </div>

              <div className="grid gap-3 md:grid-cols-2 text-xs">
                <div>
                  <strong className="flex items-center gap-1 text-emerald-700">
                    <CheckCircle2 className="h-3.5 w-3.5" /> What You Did Well
                  </strong>
                  <ul className="mt-1 list-disc pl-4 text-slate-700 space-y-0.5">
                    {q.strengths?.map((s, idx) => (
                      <li key={idx}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong className="text-amber-700">Missing / To Improve</strong>
                  <ul className="mt-1 list-disc pl-4 text-slate-700 space-y-0.5">
                    {q.missing_points?.concat(q.improvements || []).map((m, idx) => (
                      <li key={idx}>{m}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {q.suggested_improved_answer && (
                <div className="rounded-lg border border-brand-200 bg-brand-50/60 p-3 text-xs text-slate-800">
                  <strong className="text-brand-800">Stronger Example Answer: </strong>
                  {q.suggested_improved_answer}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* DEVELOPER & PORTFOLIO CONNECT SHOWCASE */}
      <section className="overflow-hidden rounded-2xl border border-indigo-200 bg-gradient-to-br from-slate-900 via-brand-900 to-indigo-950 p-6 text-white shadow-md">
        <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
          <div className="space-y-2 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-[11px] font-semibold text-indigo-200 ring-1 ring-white/15">
              <Sparkles className="h-3.5 w-3.5 text-amber-300" /> Enjoyed INTERVIEWMATE AI?
            </span>
            <h2 className="text-xl font-extrabold tracking-tight sm:text-2xl">
              Built by Nandakishore M — Full-Stack &amp; AI Developer
            </h2>
            <p className="text-xs leading-relaxed text-slate-300 sm:text-sm">
              If you liked this AI interview experience or are hiring for Full-Stack / AI roles, feel
              free to explore my portfolio, check out the source code, or connect with me!
            </p>
            <div className="flex flex-wrap gap-2 pt-1 text-[11px] text-indigo-200">
              <span className="rounded-md bg-white/10 px-2.5 py-1">React + Vite + Tailwind</span>
              <span className="rounded-md bg-white/10 px-2.5 py-1">FastAPI + Python</span>
              <span className="rounded-md bg-white/10 px-2.5 py-1">Real-Time Voice &amp; LLM</span>
              <span className="rounded-md bg-white/10 px-2.5 py-1">PostgreSQL + ReportLab PDF</span>
            </div>
          </div>

          <div className="flex flex-col gap-2.5 sm:flex-row lg:flex-col lg:min-w-[230px]">
            <a
              href="https://nandakishorem.vercel.app/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-bold text-slate-900 shadow-sm transition hover:bg-indigo-50"
            >
              <Globe className="h-4 w-4 text-brand-600" /> Visit My Portfolio
            </a>

            <a
              href="https://github.com/nandakishorem05/InterView-AI"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-white/10 px-4 py-2.5 text-sm font-semibold text-white ring-1 ring-white/20 transition hover:bg-white/20"
            >
              <Code2 className="h-4 w-4 text-indigo-200" /> View Source on GitHub
            </a>

            <button
              type="button"
              onClick={handleCopyPortfolio}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500/20 px-4 py-2 text-xs font-semibold text-emerald-200 ring-1 ring-emerald-400/30 transition hover:bg-emerald-500/30"
            >
              {copiedPortfolio ? (
                <>
                  <Check className="h-3.5 w-3.5" /> Portfolio Link Copied!
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" /> Copy Portfolio Link
                </>
              )}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
