import React, { useCallback, useEffect, useState } from 'react';
import { Route, Routes, useNavigate } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { interviewApi } from './api/client';
import AnalysisStep from './components/AnalysisStep';
import InterviewRoom from './components/InterviewRoom';
import Navbar from './components/Navbar';
import OllamaStatusBanner from './components/OllamaStatusBanner';
import ReportView from './components/ReportView';
import SessionHistory from './components/SessionHistory';
import StepIndicator from './components/StepIndicator';
import UploadStep from './components/UploadStep';

export default function App() {
  const navigate = useNavigate();

  const [aiStatus, setAiStatus] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [selectedModel, setSelectedModel] = useState(null);
  const [showAiPanel, setShowAiPanel] = useState(false);

  const [sessionId, setSessionId] = useState(null);
  const [step, setStep] = useState(1);
  const [maxStep, setMaxStep] = useState(1);

  const [resumeData, setResumeData] = useState(null);
  const [jdData, setJdData] = useState(null);
  const [compatibility, setCompatibility] = useState(null);
  const [sessionConfig, setSessionConfig] = useState(null);
  const [interviewState, setInterviewState] = useState(null);
  const [finalReport, setFinalReport] = useState(null);

  const refreshAi = useCallback(async (modelOverride) => {
    setAiLoading(true);
    try {
      const status = await interviewApi.getAiStatus(modelOverride || selectedModel);
      setAiStatus(status);
      if (status?.active_model && !selectedModel) {
        setSelectedModel(status.active_model);
      }
    } catch {
      setAiStatus({
        ollama_reachable: false,
        status_code: 'BACKEND_UNAVAILABLE',
        message: 'Backend API on http://127.0.0.1:8000 is unreachable.',
        recovery_steps: ['Start the FastAPI backend via scripts/start_backend.bat or python backend/run.py.'],
      });
    } finally {
      setAiLoading(false);
    }
  }, [selectedModel]);

  const startFreshSession = useCallback(async () => {
    try {
      const created = await interviewApi.createSession();
      setSessionId(created.session_id);
      setResumeData(null);
      setJdData(null);
      setCompatibility(null);
      setSessionConfig(null);
      setInterviewState(null);
      setFinalReport(null);
      setStep(1);
      setMaxStep(1);
      navigate('/');
    } catch {
      setSessionId(null);
    }
  }, [navigate]);

  useEffect(() => {
    refreshAi();
    startFreshSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleOpenSavedSession = async (summary) => {
    try {
      const detail = await interviewApi.getSession(summary.session_id);
      setSessionId(detail.session_id);
      setResumeData(
        detail.resume
          ? { metadata: detail.resume, parsed_resume: detail.resume.parsed }
          : null
      );
      setJdData(
        detail.job_description
          ? { ...detail.job_description, parsed_jd: detail.job_description.parsed }
          : null
      );
      setCompatibility(detail.compatibility || null);
      setSessionConfig(detail.config);

      if (detail.has_report) {
        const rep = await interviewApi.generateReport(detail.session_id);
        setFinalReport(rep);
        const st = await interviewApi.getInterviewState(detail.session_id);
        setInterviewState(st);
        setStep(4);
        setMaxStep(4);
      } else if (detail.status === 'in_progress' || detail.status === 'completed') {
        const st = await interviewApi.getInterviewState(detail.session_id);
        setInterviewState(st);
        setFinalReport(null);
        setStep(3);
        setMaxStep(3);
      } else if (detail.compatibility) {
        setStep(2);
        setMaxStep(2);
      } else {
        setStep(1);
        setMaxStep(1);
      }
      navigate('/');
    } catch {
      // ignore
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar
        aiStatus={aiStatus}
        showAiPanel={showAiPanel}
        onToggleAiPanel={() => setShowAiPanel((prev) => !prev)}
        onNewSession={startFreshSession}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <OllamaStatusBanner
          aiStatus={aiStatus}
          loading={aiLoading}
          showWhenReady={showAiPanel}
          onClose={() => setShowAiPanel(false)}
          onRefresh={() => refreshAi()}
          selectedModel={selectedModel}
          onSelectModel={(m) => {
            setSelectedModel(m);
            refreshAi(m);
          }}
        />

        <Routes>
          <Route
            path="/history"
            element={<SessionHistory onOpenSession={handleOpenSavedSession} />}
          />
          <Route
            path="/"
            element={
              !sessionId ? (
                <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white p-12 text-sm text-slate-600 shadow-sm">
                  <Loader2 className="mr-2 h-4 w-4 animate-spin text-brand-600" />
                  Connecting to INTERVIEWMATE AI local workspace...
                </div>
              ) : (
                <>
                  <StepIndicator
                    currentStep={step}
                    maxReachedStep={maxStep}
                    onStepClick={(s) => setStep(s)}
                  />

                  {step === 1 && (
                    <UploadStep
                      sessionId={sessionId}
                      selectedModel={selectedModel}
                      resumeData={resumeData}
                      jdData={jdData}
                      onResumeUploaded={setResumeData}
                      onJdUploaded={setJdData}
                      onProceedToAnalysis={(compat) => {
                        setCompatibility(compat);
                        setMaxStep((prev) => Math.max(prev, 2));
                        setStep(2);
                      }}
                    />
                  )}

                  {step === 2 && (
                    <AnalysisStep
                      sessionId={sessionId}
                      selectedModel={selectedModel}
                      parsedResume={resumeData?.parsed_resume}
                      parsedJd={jdData?.parsed_jd}
                      compatibility={compatibility}
                      initialConfig={sessionConfig}
                      onStartInterview={(state) => {
                        setInterviewState(state);
                        setMaxStep((prev) => Math.max(prev, 3));
                        setStep(3);
                      }}
                    />
                  )}

                  {step === 3 && (
                    <InterviewRoom
                      sessionId={sessionId}
                      interviewState={interviewState}
                      onStateUpdate={setInterviewState}
                      onViewReport={(rep) => {
                        setFinalReport(rep);
                        setMaxStep(4);
                        setStep(4);
                      }}
                    />
                  )}

                  {step === 4 && (
                    <ReportView report={finalReport} onStartNew={startFreshSession} />
                  )}
                </>
              )
            }
          />
        </Routes>
      </main>
    </div>
  );
}
