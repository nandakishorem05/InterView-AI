import React, { useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  FileCheck2,
  FileText,
  Loader2,
  RefreshCw,
  ScanText,
  UploadCloud,
} from 'lucide-react';
import { extractErrorMessage, interviewApi } from '../api/client';

export default function UploadStep({
  sessionId,
  selectedModel,
  resumeData,
  jdData,
  onResumeUploaded,
  onJdUploaded,
  onProceedToAnalysis,
}) {
  const [resumeLoading, setResumeLoading] = useState(false);
  const [jdLoading, setJdLoading] = useState(false);
  const [compatLoading, setCompatLoading] = useState(false);
  const [jdMode, setJdMode] = useState('text'); // 'text' | 'file'
  const [jdText, setJdText] = useState(jdData?.raw_text || '');
  const [error, setError] = useState(null);
  const [jdError, setJdError] = useState(null);

  const handleResumeChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setResumeLoading(true);
    try {
      const res = await interviewApi.uploadResume(sessionId, file, selectedModel);
      onResumeUploaded(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setResumeLoading(false);
      e.target.value = '';
    }
  };

  const handleJdSubmitText = async (e) => {
    e.preventDefault();
    setError(null);
    setJdError(null);
    setJdLoading(true);
    try {
      const res = await interviewApi.uploadJobDescription(sessionId, {
        jdText,
        modelName: selectedModel,
      });
      onJdUploaded({ ...res, raw_text: jdText });
    } catch (err) {
      onJdUploaded(null);
      setJdError(extractErrorMessage(err));
    } finally {
      setJdLoading(false);
    }
  };

  const handleJdFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setJdError(null);
    setJdLoading(true);
    try {
      const res = await interviewApi.uploadJobDescription(sessionId, {
        file,
        modelName: selectedModel,
      });
      onJdUploaded(res);
    } catch (err) {
      onJdUploaded(null);
      setJdError(extractErrorMessage(err));
    } finally {
      setJdLoading(false);
      e.target.value = '';
    }
  };

  const handleRunCompatibility = async () => {
    setError(null);
    setCompatLoading(true);
    try {
      const res = await interviewApi.analyzeCompatibility(sessionId, selectedModel);
      onProceedToAnalysis(res.compatibility);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCompatLoading(false);
    }
  };

  const bothReady = Boolean(resumeData && jdData);

  return (
    <div className="space-y-5 sm:space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-rose-900">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 text-rose-600 shrink-0" />
            <div className="min-w-0">
              <p className="text-sm font-semibold break-words">{error.message}</p>
              {error.recoverySteps?.length > 0 && (
                <ul className="mt-1.5 list-disc pl-4 text-xs text-rose-800 space-y-0.5">
                  {error.recoverySteps.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2 lg:gap-6">
        {/* STEP 1: RESUME UPLOAD */}
        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <FileText className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Step 1: Upload Resume</h2>
                <p className="text-xs text-slate-500">PDF or DOCX (multi-page &amp; OCR supported)</p>
              </div>
            </div>
            {resumeData && (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                <CheckCircle2 className="h-3.5 w-3.5" /> Uploaded &amp; Ready
              </span>
            )}
          </div>

          <label
            className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 px-4 py-6 text-center transition sm:px-6 sm:py-8 ${
              resumeLoading
                ? 'border-dashed border-brand-300 bg-brand-50/40'
                : resumeData
                ? 'border-solid border-emerald-400 bg-emerald-50/60 hover:bg-emerald-50'
                : 'border-dashed border-slate-300 bg-slate-50/70 hover:border-brand-400 hover:bg-brand-50/30'
            }`}
          >
            {resumeLoading ? (
              <>
                <Loader2 className="mb-2 h-8 w-8 animate-spin text-brand-600" />
                <p className="text-sm font-semibold text-slate-800">
                  Extracting &amp; analyzing your resume...
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Reading pages, skills, and project details
                </p>
              </>
            ) : resumeData ? (
              <>
                <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                  <FileCheck2 className="h-6 w-6" />
                </div>
                <p className="text-sm font-bold text-emerald-950 break-all">
                  {resumeData.metadata.filename}
                </p>
                <p className="mt-1 text-xs font-medium text-emerald-800">
                  Uploaded successfully • {resumeData.metadata.page_count} page(s) •{' '}
                  {Math.max(1, Math.round(resumeData.metadata.file_size_bytes / 1024))} KB
                </p>
                <div className="mt-3 flex flex-wrap items-center justify-center gap-1.5 text-[11px]">
                  <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 font-medium text-slate-700 ring-1 ring-emerald-200">
                    <ScanText className="h-3 w-3 text-emerald-600" />
                    {resumeData.metadata.extraction_method}
                  </span>
                  <span className="rounded-full bg-white px-2.5 py-0.5 font-semibold text-slate-800 ring-1 ring-emerald-200">
                    Projects Found: {resumeData.parsed_resume.projects?.length || 0}
                  </span>
                  <span className="rounded-full bg-white px-2.5 py-0.5 font-semibold text-slate-800 ring-1 ring-emerald-200">
                    Skills Found: {resumeData.parsed_resume.technical_skills?.length || 0}
                  </span>
                </div>
                <span className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800 shadow-sm ring-1 ring-emerald-300">
                  <RefreshCw className="h-3.5 w-3.5" /> Tap to replace resume (.pdf / .docx)
                </span>
              </>
            ) : (
              <>
                <UploadCloud className="mb-2 h-9 w-9 text-brand-500" />
                <p className="text-sm font-semibold text-slate-800">
                  Tap or click to select Resume (.pdf or .docx)
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Max 10 MB • Automatic text, table &amp; OCR extraction
                </p>
              </>
            )}
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              disabled={resumeLoading}
              onChange={handleResumeChange}
            />
          </label>
        </section>

        {/* STEP 2: JOB DESCRIPTION */}
        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Briefcase className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Step 2: Job Description</h2>
                <p className="text-xs text-slate-500">Enter a job title, paste JD, or upload PDF / DOCX / Image</p>
              </div>
            </div>
            {jdData && (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                <CheckCircle2 className="h-3.5 w-3.5" /> Ready
              </span>
            )}
          </div>

          <div className="mb-3 flex rounded-lg bg-slate-100 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setJdMode('text')}
              className={`flex-1 rounded-md py-2 transition ${
                jdMode === 'text' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Type Title / Paste Text
            </button>
            <button
              type="button"
              onClick={() => setJdMode('file')}
              className={`flex-1 rounded-md py-2 transition ${
                jdMode === 'file' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Upload PDF / DOCX / Image
            </button>
          </div>

          {jdMode === 'text' ? (
            <form onSubmit={handleJdSubmitText} className="space-y-3">
              <textarea
                rows={5}
                value={jdText}
                onChange={(e) => setJdText(e.target.value)}
                placeholder="Paste a full Job Description OR just type a job title (e.g., MERN Stack Developer)..."
                className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-800 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
              <button
                type="submit"
                disabled={jdLoading || jdText.trim().length < 2}
                className={`inline-flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-50 ${
                  jdData ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-slate-900 hover:bg-slate-800'
                }`}
              >
                {jdLoading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Analyzing Job Description...
                  </>
                ) : jdData ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" /> JD Analyzed (Tap to Re-analyze)
                  </>
                ) : (
                  'Analyze Job Description'
                )}
              </button>
            </form>
          ) : (
            <label
              className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 px-4 py-6 text-center transition sm:px-6 sm:py-8 ${
                jdLoading
                  ? 'border-dashed border-brand-300 bg-brand-50/40'
                  : jdData?.original_filename
                  ? 'border-solid border-emerald-400 bg-emerald-50/60 hover:bg-emerald-50'
                  : 'border-dashed border-slate-300 bg-slate-50/70 hover:border-brand-400'
              }`}
            >
              {jdLoading ? (
                <>
                  <Loader2 className="mb-2 h-8 w-8 animate-spin text-brand-600" />
                  <p className="text-sm font-semibold">Extracting &amp; analyzing JD...</p>
                </>
              ) : jdData?.original_filename ? (
                <>
                  <FileCheck2 className="mb-2 h-8 w-8 text-emerald-600" />
                  <p className="text-sm font-bold text-emerald-950 break-all">
                    {jdData.original_filename}
                  </p>
                  <p className="mt-1 text-xs text-emerald-800">
                    Role: {jdData.parsed_jd.job_title}
                  </p>
                  <span className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-emerald-800 shadow-sm ring-1 ring-emerald-300">
                    <RefreshCw className="h-3.5 w-3.5" /> Tap to replace JD file or image
                  </span>
                </>
              ) : (
                <>
                  <UploadCloud className="mb-2 h-8 w-8 text-indigo-500" />
                  <p className="text-sm font-semibold text-slate-800">
                    Tap to upload JD (.pdf, .docx, .png, .jpg)
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Supports PDF, Word docs, or job-post screenshots
                  </p>
                </>
              )}
              <input
                type="file"
                accept=".pdf,.docx,.png,.jpg,.jpeg,.webp"
                className="hidden"
                disabled={jdLoading}
                onChange={handleJdFileChange}
              />
            </label>
          )}

          {jdError && (
            <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <div>
                  <p className="font-semibold">{jdError.message}</p>
                  {jdError.recoverySteps?.length > 0 && (
                    <ul className="mt-1 list-disc pl-4 text-rose-800">
                      {jdError.recoverySteps.map((s, idx) => (
                        <li key={idx}>{s}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          )}

          {jdData && (
            <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-3 text-xs text-slate-700">
              <p className="font-semibold text-slate-900">
                Detected Role: {jdData.parsed_jd.job_title}
              </p>
              <p className="mt-1 text-slate-600">
                Required Skills: {jdData.parsed_jd.required_skills?.slice(0, 6).join(', ') || 'Extracted'}
              </p>
            </div>
          )}
        </section>
      </div>

      {/* PROCEED TO COMPATIBILITY */}
      <div className="flex items-center justify-end rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <button
          type="button"
          disabled={!bothReady || compatLoading}
          onClick={handleRunCompatibility}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
        >
          {compatLoading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" /> Comparing Resume &amp; JD...
            </>
          ) : (
            <>
              Compare Resume &amp; Job Description <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}
