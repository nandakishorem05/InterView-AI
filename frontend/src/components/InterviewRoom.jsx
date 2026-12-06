import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Clock,
  FileBarChart2,
  Loader2,
  MessageSquare,
  Mic,
  MicOff,
  PhoneCall,
  PhoneOff,
  Radio,
  Send,
  StopCircle,
  User,
  Volume2,
} from 'lucide-react';
import { extractErrorMessage, interviewApi } from '../api/client';
import { useVoiceControls } from '../hooks/useVoiceControls';

function formatTimer(seconds) {
  const m = Math.floor(seconds / 60)
    .toString()
    .padStart(2, '0');
  const s = (seconds % 60).toString()
    .padStart(2, '0');
  return `${m}:${s}`;
}

export default function InterviewRoom({
  sessionId,
  interviewState,
  onStateUpdate,
  onViewReport,
}) {
  const [answer, setAnswer] = useState('');
  const [answerMode, setAnswerMode] = useState('voice');
  const [submitting, setSubmitting] = useState(false);
  const [ending, setEnding] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [error, setError] = useState(null);
  const [elapsed, setElapsed] = useState(interviewState?.elapsed_seconds || 0);

  const chatContainerRef = useRef(null);
  const lastSpokenTurnRef = useRef(-1);
  const submittingRef = useRef(false);

  const {
    voiceEnabled,
    setVoiceEnabled,
    autoSendOnPause,
    setAutoSendOnPause,
    isSpeaking,
    isRecording,
    isTranscribing,
    voiceError,
    setVoiceError,
    speakText,
    stopSpeaking,
    startRecording,
    stopRecording,
  } = useVoiceControls(true);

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
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, []);

  useEffect(() => {
    const el = chatContainerRef.current;
    if (el) {
      el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    }
  }, [turns.length, submitting]);

  const submitTextOrVoice = useCallback(
    async (textToSend, modeOverride) => {
      const cleaned = (textToSend ?? answer).trim();
      if (!cleaned || submittingRef.current || isCompleted) return;

      submittingRef.current = true;
      setError(null);
      stopSpeaking();
      stopRecording();
      setSubmitting(true);
      try {
        const updated = await interviewApi.submitAnswer(
          sessionId,
          cleaned,
          modeOverride || answerMode
        );
        setAnswer('');
        setAnswerMode(voiceEnabled ? 'voice' : 'text');
        onStateUpdate(updated);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        submittingRef.current = false;
        setSubmitting(false);
      }
    },
    [answer, answerMode, isCompleted, onStateUpdate, sessionId, stopRecording, stopSpeaking, voiceEnabled]
  );

  const beginVoiceListening = useCallback(() => {
    if (isCompleted || submittingRef.current) return;
    setAnswerMode('voice');
    startRecording({
      onTranscriptChunk: (txt) => setAnswer(txt),
      onFinalTranscript: (txt) => setAnswer(txt),
      onAutoSubmit: (spokenText) => submitTextOrVoice(spokenText, 'voice'),
      silenceMs: 2400,
    });
  }, [isCompleted, startRecording, submitTextOrVoice]);

  // Real-Time Voice Loop: AI speaks new turn -> automatically starts listening
  useEffect(() => {
    if (
      voiceEnabled &&
      latestTurn &&
      latestTurn.turn_index !== lastSpokenTurnRef.current &&
      latestTurn.candidate_answer == null
    ) {
      lastSpokenTurnRef.current = latestTurn.turn_index;
      speakText(latestTurn.interviewer_message, {
        force: true,
        onFinished: () => {
          if (!isCompleted && latestTurn.next_action !== 'end_interview') {
            beginVoiceListening();
          }
        },
      });
    }
  }, [voiceEnabled, latestTurn, speakText, beginVoiceListening, isCompleted]);

  const handleToggleLiveVoiceCall = () => {
    setVoiceError(null);
    if (voiceEnabled) {
      stopSpeaking();
      stopRecording();
      setVoiceEnabled(false);
      setAnswerMode('text');
    } else {
      setVoiceEnabled(true);
      setAnswerMode('voice');
      if (latestTurn && latestTurn.candidate_answer == null && !isCompleted) {
        lastSpokenTurnRef.current = latestTurn.turn_index;
        speakText(latestTurn.interviewer_message, {
          force: true,
          onFinished: () => beginVoiceListening(),
        });
      }
    }
  };

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    await submitTextOrVoice(answer, answerMode);
  };

  const handleEndEarly = async () => {
    setError(null);
    stopSpeaking();
    stopRecording();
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
    if (isSpeaking) stopSpeaking();
    if (isRecording) {
      stopRecording();
    } else {
      beginVoiceListening();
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
              <span
                className={`inline-flex h-2.5 w-2.5 rounded-full ${
                  voiceEnabled && !isCompleted ? 'bg-rose-500 animate-ping' : 'bg-emerald-500'
                }`}
              />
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
              onClick={handleToggleLiveVoiceCall}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold ring-1 transition ${
                voiceEnabled
                  ? 'bg-emerald-600 text-white ring-emerald-600 shadow-sm hover:bg-emerald-700'
                  : 'bg-brand-50 text-brand-700 ring-brand-200 hover:bg-brand-100'
              }`}
            >
              {voiceEnabled ? (
                <>
                  <PhoneOff className="h-3.5 w-3.5" /> End Voice Call (Switch to Chat)
                </>
              ) : (
                <>
                  <PhoneCall className="h-3.5 w-3.5" /> Start Real-Time Voice Call
                </>
              )}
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

      {/* REAL-TIME VOICE CALL STAGE */}
      {voiceEnabled && !isCompleted && (
        <div className="rounded-2xl border border-brand-200 bg-gradient-to-br from-slate-900 via-brand-900 to-slate-900 p-4 text-white shadow-md sm:p-6">
          <div className="flex flex-col items-center text-center space-y-4">
            <div className="relative flex items-center justify-center">
              {(isSpeaking || isRecording) && (
                <span
                  className={`absolute h-24 w-24 rounded-full opacity-35 animate-ping ${
                    isSpeaking ? 'bg-indigo-400' : 'bg-emerald-400'
                  }`}
                />
              )}
              <div
                className={`relative flex h-20 w-20 items-center justify-center rounded-full shadow-lg transition ${
                  isSpeaking
                    ? 'bg-indigo-500'
                    : isRecording
                    ? 'bg-emerald-500'
                    : submitting
                    ? 'bg-amber-500'
                    : 'bg-slate-700'
                }`}
              >
                {submitting ? (
                  <Loader2 className="h-9 w-9 animate-spin" />
                ) : isSpeaking ? (
                  <Volume2 className="h-9 w-9" />
                ) : isRecording ? (
                  <Radio className="h-9 w-9 animate-pulse" />
                ) : (
                  <MicOff className="h-9 w-9 text-slate-300" />
                )}
              </div>
            </div>

            <div>
              <p className="text-sm font-bold tracking-wide uppercase text-indigo-200">
                {submitting
                  ? 'Interviewer is thinking...'
                  : isSpeaking
                  ? 'Interviewer is speaking...'
                  : isRecording
                  ? 'Listening — speak naturally...'
                  : 'Mic paused — click Speak to answer'}
              </p>
              {latestTurn && (
                <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-100">
                  “{latestTurn.interviewer_message}”
                </p>
              )}
            </div>

            {/* Live spoken transcript box */}
            <div className="w-full max-w-2xl rounded-xl bg-white/10 p-3 text-left backdrop-blur">
              <div className="mb-1 flex items-center justify-between text-[11px] text-indigo-200">
                <span>Live Spoken Transcript (editable)</span>
                <label className="inline-flex cursor-pointer items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={autoSendOnPause}
                    onChange={(e) => setAutoSendOnPause(e.target.checked)}
                    className="rounded border-white/30"
                  />
                  Auto-send on 2.5s pause
                </label>
              </div>
              <textarea
                rows={2}
                value={answer}
                disabled={submitting}
                onChange={(e) => setAnswer(e.target.value)}
                placeholder={
                  isSpeaking
                    ? 'Wait for the interviewer to finish speaking, or click Interrupt & Speak...'
                    : 'Start speaking into your microphone...'
                }
                className="w-full rounded-lg bg-slate-950/60 p-2.5 text-sm text-white placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-emerald-400"
              />
            </div>

            <div className="flex flex-wrap items-center justify-center gap-2.5">
              <button
                type="button"
                onClick={toggleMic}
                disabled={submitting || isTranscribing}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold shadow transition ${
                  isRecording
                    ? 'bg-rose-600 text-white hover:bg-rose-700'
                    : 'bg-emerald-500 text-white hover:bg-emerald-600'
                }`}
              >
                {isRecording ? (
                  <>
                    <MicOff className="h-4 w-4" /> Pause Mic
                  </>
                ) : (
                  <>
                    <Mic className="h-4 w-4" /> {isSpeaking ? 'Interrupt & Speak' : 'Speak Answer'}
                  </>
                )}
              </button>

              <button
                type="button"
                disabled={submitting || !answer.trim()}
                onClick={() => submitTextOrVoice(answer, 'voice')}
                className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2 text-xs font-bold text-white shadow hover:bg-brand-500 disabled:opacity-40"
              >
                <Send className="h-4 w-4" /> Send Answer Now
              </button>

              {latestTurn && (
                <button
                  type="button"
                  onClick={() =>
                    isSpeaking
                      ? stopSpeaking()
                      : speakText(latestTurn.interviewer_message, { force: true })
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/20"
                >
                  <Volume2 className="h-4 w-4" /> {isSpeaking ? 'Stop Audio' : 'Replay Question'}
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* CONVERSATION TRANSCRIPT HISTORY (UNDER THE CALL STAGE) */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5 sm:px-6">
          <span className="text-xs font-bold uppercase tracking-wide text-slate-600">
            Interview Chat &amp; Live Transcript
          </span>
          <span className="text-[11px] text-slate-400">
            {turns.length} message(s)
          </span>
        </div>
        <div
          ref={chatContainerRef}
          className={`${
            voiceEnabled && !isCompleted ? 'h-[250px] sm:h-[300px]' : 'h-[380px] sm:h-[440px]'
          } overflow-y-auto p-3 space-y-4 sm:p-6`}
        >
        {turns.map((turn) => (
          <div key={turn.turn_index} className="space-y-3">
            {/* AI Interviewer Message */}
            <div className="flex items-start gap-2.5 sm:gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white sm:h-9 sm:w-9">
                <Bot className="h-4 w-4 sm:h-5 sm:w-5" />
              </div>
              <div className="max-w-[85%] rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-800 sm:max-w-3xl sm:px-4 sm:py-3">
                <div className="mb-1.5 flex flex-wrap items-center gap-2 text-[11px] font-semibold">
                  <span className="text-brand-700">INTERVIEWMATE AI</span>
                  <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200">
                    {turn.is_follow_up ? 'Follow-Up' : turn.question_type}
                  </span>
                  <span className="rounded bg-white px-2 py-0.5 text-slate-500 ring-1 ring-slate-200">
                    {turn.topic}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      isSpeaking
                        ? stopSpeaking()
                        : speakText(turn.interviewer_message, { force: true })
                    }
                    className="inline-flex items-center gap-1 text-brand-600 hover:underline"
                  >
                    <Volume2 className="h-3 w-3" /> {isSpeaking ? 'Stop' : 'Speak'}
                  </button>
                </div>
                <p className="whitespace-pre-line leading-relaxed">{turn.interviewer_message}</p>
              </div>
            </div>

            {/* Candidate Answer */}
            {turn.candidate_answer && (
              <div className="flex items-start justify-end gap-2.5 sm:gap-3">
                <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-brand-600 px-3.5 py-2.5 text-sm text-white shadow-sm sm:max-w-3xl sm:px-4 sm:py-3">
                  <div className="mb-1 flex items-center justify-end gap-2 text-[11px] text-brand-100">
                    <span>You ({turn.answer_mode})</span>
                  </div>
                  <p className="whitespace-pre-line leading-relaxed">{turn.candidate_answer}</p>
                </div>
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-white sm:h-9 sm:w-9">
                  <User className="h-4 w-4 sm:h-5 sm:w-5" />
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
        </div>
      </div>

      {/* CHAT COMPOSER OR FINAL REPORT ACTION */}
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
        !voiceEnabled && (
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
              placeholder="Type your answer clearly (Ctrl+Enter to submit), or click 'Start Real-Time Voice Call' above to talk..."
              className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-800 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-[11px] text-slate-400">
                <MessageSquare className="h-3.5 w-3.5 text-slate-400" />
                <span>Tip: Press Ctrl + Enter to submit quickly, or switch to Real-Time Voice Call anytime.</span>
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
        )
      )}
    </div>
  );
}
