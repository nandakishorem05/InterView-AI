import React, { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Clock,
  FileBarChart2,
  Loader2,
  Mic,
  MicOff,
  Send,
  StopCircle,
  User,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { extractErrorMessage, interviewApi } from '../api/client';
import { useVoiceControls } from '../hooks/useVoiceControls';

function formatTimer(seconds) {
  const m = Math.floor(seconds / 60)
    .toString()
    .padStart(2, '0');
  const s = (seconds % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

export default function InterviewRoom({
  sessionId,
  interviewState,
  onStateUpdate,
  onViewReport,
}) {
  const [answer, setAnswer] = useState('');
  const [answerMode, setAnswerMode] = useState('text');
  const [submitting, setSubmitting] = useState(false);
  const [ending, setEnding] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [error, setError] = useState(null);
  const [elapsed, setElapsed] = useState(interviewState?.elapsed_seconds || 0);

  const chatBottomRef = useRef(null);
  const lastSpokenTurnRef = useRef(-1);

  const {
    voiceEnabled,
    setVoiceEnabled,
    isSpeaking,
    isRecording,
    isTranscribing,
    voiceError,
    speakText,
    stopSpeaking,
    startRecording,
    stopRecording,
  } = useVoiceControls();

  const turns = interviewState?.turns || [];
  const isCompleted = interviewState?.is_completed || interviewState?.status === 'completed';
  const latestTurn = turns[turns.length - 1];

  useEffect(() => {
    setElapsed(interviewState?.elapsed_seconds || 0);
  }, [interviewState?.elapsed_seconds]);

  useEffect(() => {
    if (isCompleted) return undefined;
    const timer = setInterval(() => setElapsed((prev) => prev + 1), 1000);
    return () => clearInterval(timer);
  }, [isCompleted]);

  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [turns.length]);

  useEffect(() => {
    if (
      voiceEnabled &&
      latestTurn &&
      latestTurn.turn_index !== lastSpokenTurnRef.current &&
      latestTurn.candidate_answer == null
    ) {
      lastSpokenTurnRef.current = latestTurn.turn_index;
      speakText(latestTurn.interviewer_message);
    }
  }, [voiceEnabled, latestTurn, speakText]);

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (!answer.trim() || submitting || isCompleted) return;

    setError(null);
    stopSpeaking();
    if (isRecording) stopRecording();
    setSubmitting(true);
    try {
      const updated = await interviewApi.submitAnswer(sessionId, answer.trim(), answerMode);
      setAnswer('');
      setAnswerMode('text');
      onStateUpdate(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleEndEarly = async () => {
    setError(null);
    stopSpeaking();
    if (isRecording) stopRecording();
    setEnding(true);
    try {
      const updated = await interviewApi.endInterview(sessionId);
      onStateUpdate(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setEnding(false);
    }
  };

  const handleGenerateReport = async () => {
    setError(null);
    setGeneratingReport(true);
    try {
      const report = await interviewApi.generateReport(sessionId);
      onViewReport(report);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setGeneratingReport(false);
    }
  };

  const toggleMic = () => {
    if (isRecording) {
      stopRecording();
    } else {
      setAnswerMode('voice');
      startRecording({
        onTranscriptChunk: (txt) => setAnswer(txt),
        onFinalTranscript: (txt) => setAnswer(txt),
      });
    }
  };

  const answeredCount = turns.filter((t) => t.candidate_answer !== null).length;
  const totalQ = interviewState?.total_questions || 10;
  const progressPct = Math.min(100, Math.round((answeredCount / totalQ) * 100));

  return (
    <div className="space-y-4">
      {/* LIVE INTERVIEW TOP STATUS BAR */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
              <h2 className="text-base font-bold text-slate-900">
                {interviewState?.target_job_title || 'Practice Interview'}
              </h2>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                {interviewState?.config?.interview_type} • {interviewState?.config?.interview_style}
              </span>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              Question {Math.min(totalQ, interviewState?.current_question_number || 1)} of {totalQ}
              {latestTurn?.difficulty ? ` • Adaptive Difficulty: ${latestTurn.difficulty}` : ''}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700">
              <Clock className="h-3.5 w-3.5 text-brand-600" />
              {formatTimer(elapsed)} / {interviewState?.config?.duration_minutes}:00
            </div>

            <button
              type="button"
              onClick={() => {
                if (voiceEnabled) stopSpeaking();
                setVoiceEnabled(!voiceEnabled);
              }}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ring-1 transition ${
                voiceEnabled
                  ? 'bg-brand-50 text-brand-700 ring-brand-200'
                  : 'bg-white text-slate-600 ring-slate-200 hover:bg-slate-50'
              }`}
            >
              {voiceEnabled ? <Volume2 className="h-3.5 w-3.5" /> : <VolumeX className="h-3.5 w-3.5" />}
              Voice {voiceEnabled ? 'ON' : 'OFF'}
            </button>

            {!isCompleted && (
              <button
                type="button"
                disabled={ending || submitting}
                onClick={handleEndEarly}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
              >
                <StopCircle className="h-3.5 w-3.5" />
                End Interview
              </button>
            )}
          </div>
        </div>

        {/* PROGRESS BAR */}
        <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-brand-600 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {(error || voiceError) && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-900">
          <div className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 text-rose-600 shrink-0" />
            <div>
              <p className="font-semibold">{error?.message || voiceError}</p>
              {error?.recoverySteps?.length > 0 && (
                <ul className="mt-1 list-disc pl-4">
                  {error.recoverySteps.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {/* CONVERSATION THREAD */}
      <div className="h-[460px] overflow-y-auto rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-4 sm:p-6">
        {turns.map((turn) => (
          <div key={turn.turn_index} className="space-y-3">
            {/* AI Interviewer Message */}
            <div className="flex items-start gap-3">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white">
                <Bot className="h-5 w-5" />
              </div>
              <div className="max-w-3xl rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-800">
                <div className="mb-1.5 flex flex-wrap items-center gap-2 text-[11px] font-semibold">
                  <span className="text-brand-700">INTERVIEWMATE AI</span>
                  <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200">
                    {turn.is_follow_up ? 'Follow-Up' : turn.question_type}
                  </span>
                  <span className="rounded bg-white px-2 py-0.5 text-slate-500 ring-1 ring-slate-200">
                    {turn.topic}
                  </span>
                  {voiceEnabled && (
                    <button
                      type="button"
                      onClick={() => (isSpeaking ? stopSpeaking() : speakText(turn.interviewer_message))}
                      className="inline-flex items-center gap-1 text-brand-600 hover:underline"
                    >
                      <Volume2 className="h-3 w-3" /> {isSpeaking ? 'Stop' : 'Speak'}
                    </button>
                  )}
                </div>
                <p className="whitespace-pre-line leading-relaxed">{turn.interviewer_message}</p>
              </div>
            </div>

            {/* Candidate Answer */}
            {turn.candidate_answer && (
              <div className="flex items-start justify-end gap-3">
                <div className="max-w-3xl rounded-2xl rounded-tr-sm bg-brand-600 px-4 py-3 text-sm text-white shadow-sm">
                  <div className="mb-1 flex items-center justify-end gap-2 text-[11px] text-brand-100">
                    <span>You ({turn.answer_mode})</span>
                  </div>
                  <p className="whitespace-pre-line leading-relaxed">{turn.candidate_answer}</p>
                </div>
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-white">
                  <User className="h-5 w-5" />
                </div>
              </div>
            )}
          </div>
        ))}

        {submitting && (
          <div className="flex items-center gap-2.5 text-xs font-medium text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
            Interviewer is reviewing your response and preparing the next question...
          </div>
        )}
        <div ref={chatBottomRef} />
      </div>

      {/* ANSWER COMPOSER OR FINAL REPORT ACTION */}
      {isCompleted ? (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 shadow-sm">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-7 w-7 text-emerald-600 shrink-0" />
            <div>
              <h3 className="text-base font-bold text-emerald-950">Interview Completed!</h3>
              <p className="text-xs text-emerald-800">
                {answeredCount > 0
                  ? `You answered ${answeredCount} question(s). Generate your detailed scorecard and study plan.`
                  : 'Session ended before any questions were answered.'}
              </p>
            </div>
          </div>
          {answeredCount > 0 && (
            <button
              type="button"
              disabled={generatingReport}
              onClick={handleGenerateReport}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
            >
              {generatingReport ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Generating Evaluation Report...
                </>
              ) : (
                <>
                  <FileBarChart2 className="h-4 w-4" /> View Final Evaluation Report
                </>
              )}
            </button>
          )}
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-3"
        >
          <textarea
            rows={4}
            value={answer}
            disabled={submitting}
            onChange={(e) => setAnswer(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                handleSubmit();
              }
            }}
            placeholder={
              voiceEnabled
                ? 'Click the microphone to speak your answer (you can review & edit before submitting), or type here...'
                : 'Type your answer clearly (Ctrl+Enter to submit)...'
            }
            className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-800 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              {voiceEnabled && (
                <button
                  type="button"
                  onClick={toggleMic}
                  disabled={submitting || isTranscribing}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                    isRecording
                      ? 'bg-rose-600 text-white animate-pulse'
                      : 'bg-slate-100 text-slate-800 hover:bg-slate-200'
                  }`}
                >
                  {isRecording ? (
                    <>
                      <MicOff className="h-4 w-4" /> Stop Recording
                    </>
                  ) : (
                    <>
                      <Mic className="h-4 w-4 text-brand-600" />{' '}
                      {isTranscribing ? 'Transcribing...' : 'Record Voice Answer'}
                    </>
                  )}
                </button>
              )}
              <span className="text-[11px] text-slate-400">
                {voiceEnabled
                  ? 'Review or edit your transcribed text before submitting.'
                  : 'Tip: Press Ctrl + Enter to submit quickly.'}
              </span>
            </div>

            <button
              type="submit"
              disabled={submitting || !answer.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Submitting...
                </>
              ) : (
                <>
                  <Send className="h-4 w-4" /> Submit Answer
                </>
              )}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
