import React from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Download,
  ExternalLink,
  RotateCcw,
  Sparkles,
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

export default function ReportView({ report, onStartNew }) {
  if (!report) return null;

  const competencyData = [
    { metric: 'Technical', score: report.technical_knowledge_score },
    { metric: 'Communication', score: report.communication_score },
    { metric: 'Problem Solving', score: report.problem_solving_score },
    { metric: 'Resume Projects', score: report.resume_project_score },
    { metric: 'JD Relevance', score: report.jd_relevance_score },
    { metric: 'HR / Behavioural', score: report.hr_behavioural_score },
  ];

  return (
    <div className="space-y-6">
      {/* PRACTICE ASSESSMENT DISCLAIMER */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <p>{report.disclaimer}</p>
      </div>

      {/* HEADER & OVERALL SCORE */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
              Final Practice Evaluation Report
            </span>
            <h1 className="mt-1 text-2xl font-extrabold text-slate-900">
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
      </section>

      {/* VISUAL CHARTS */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-bold text-slate-900">Competency Radar</h2>
          <div className="h-72 w-full">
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

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-sm font-bold text-slate-900">Score Breakdown (/100)</h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={competencyData} layout="vertical" margin={{ left: 25, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="metric" width={115} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="score" fill="#4f46e5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* READINESS & FEEDBACK */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <TrendingUp className="h-5 w-5 text-brand-600" /> Hiring-Readiness Assessment
          </h2>
          <p className="rounded-xl bg-brand-50 p-3.5 text-sm font-semibold text-brand-900 ring-1 ring-brand-200">
            {report.hiring_readiness_assessment}
          </p>
          <h3 className="pt-2 text-sm font-bold text-slate-900">Final Interviewer Feedback</h3>
          <p className="text-sm leading-relaxed text-slate-600">{report.final_interviewer_feedback}</p>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div>
            <h2 className="mb-2 flex items-center gap-2 text-base font-bold text-slate-900">
              <Sparkles className="h-5 w-5 text-amber-500" /> Weak Areas & Study Topics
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
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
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
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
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
                <span className="rounded-full bg-brand-100 px-3 py-0.5 text-xs font-extrabold text-brand-800">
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
    </div>
  );
}
