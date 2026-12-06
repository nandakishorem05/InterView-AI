import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 180000,
});

export function extractErrorMessage(err) {
  const detail = err?.response?.data?.detail;
  if (detail && typeof detail === 'object') {
    return {
      code: detail.code || 'ERROR',
      message: detail.message || 'An unexpected error occurred.',
      recoverySteps: detail.recovery_steps || [],
    };
  }
  if (typeof detail === 'string') {
    return { code: 'ERROR', message: detail, recoverySteps: [] };
  }
  if (err?.code === 'ERR_NETWORK' || err?.message?.includes('Network Error')) {
    return {
      code: 'BACKEND_UNAVAILABLE',
      message: 'Cannot reach the local FastAPI backend on http://127.0.0.1:8000.',
      recoverySteps: [
        'Start the backend server using scripts/start_backend.bat or `python backend/run.py`.',
        'Verify no firewall or port conflict is blocking port 8000.',
      ],
    };
  }
  return {
    code: 'ERROR',
    message: err?.message || 'An unexpected error occurred.',
    recoverySteps: [],
  };
}

export function getLocalGreeting() {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 12) return 'Good morning';
  if (hour >= 12 && hour < 17) return 'Good afternoon';
  if (hour >= 17 && hour < 22) return 'Good evening';
  return 'Hello';
}

export const interviewApi = {
  getHealth: () => api.get('/health').then((r) => r.data),
  getAiStatus: (model) =>
    api.get('/health/ai', { params: model ? { model } : {} }).then((r) => r.data),

  createSession: () => api.post('/sessions').then((r) => r.data),
  listSessions: () => api.get('/sessions').then((r) => r.data),
  getSession: (id) => api.get(`/sessions/${id}`).then((r) => r.data),
  deleteSession: (id) => api.delete(`/sessions/${id}`).then((r) => r.data),

  uploadResume: (sessionId, file, modelName) => {
    const form = new FormData();
    form.append('file', file);
    if (modelName) form.append('model_name', modelName);
    return api
      .post(`/sessions/${sessionId}/resume`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },

  uploadJobDescription: (sessionId, { jdText, file, modelName }) => {
    const form = new FormData();
    if (jdText) form.append('jd_text', jdText);
    if (file) form.append('file', file);
    if (modelName) form.append('model_name', modelName);
    return api
      .post(`/sessions/${sessionId}/jd`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },

  analyzeCompatibility: (sessionId, modelName) =>
    api
      .post(`/sessions/${sessionId}/analyze-compatibility`, null, {
        params: modelName ? { model_name: modelName } : {},
      })
      .then((r) => r.data),

  configureInterview: (sessionId, config) =>
    api.post(`/sessions/${sessionId}/configure`, config).then((r) => r.data),

  startInterview: (sessionId) =>
    api
      .post(`/sessions/${sessionId}/start`, null, {
        params: { local_greeting: getLocalGreeting() },
      })
      .then((r) => r.data),

  submitAnswer: (sessionId, answer, answerMode = 'text') =>
    api
      .post(`/sessions/${sessionId}/answer`, { answer, answer_mode: answerMode })
      .then((r) => r.data),

  endInterview: (sessionId) =>
    api.post(`/sessions/${sessionId}/end`).then((r) => r.data),

  getInterviewState: (sessionId) =>
    api.get(`/sessions/${sessionId}/state`).then((r) => r.data),

  generateReport: (sessionId, regenerate = false) =>
    api
      .post(`/sessions/${sessionId}/report`, null, { params: { regenerate } })
      .then((r) => r.data),

  getReportPdfUrl: (sessionId) => `${API_BASE}/sessions/${sessionId}/report/pdf`,

  getVoiceCapabilities: () => api.get('/voice/capabilities').then((r) => r.data),

  transcribeAudio: (blob) => {
    const form = new FormData();
    form.append('file', blob, 'recording.webm');
    return api
      .post('/voice/transcribe', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },
};
