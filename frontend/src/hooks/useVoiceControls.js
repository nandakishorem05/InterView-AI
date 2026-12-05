import { useCallback, useEffect, useRef, useState } from 'react';
import { interviewApi } from '../api/client';

function pickNaturalEnglishVoice() {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return null;
  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) return null;

  const preferredKeywords = [
    'Natural',
    'Aria',
    'Jenny',
    'Guy',
    'Google US English',
    'Google UK English',
    'Microsoft Zira',
    'Microsoft David',
  ];
  for (const kw of preferredKeywords) {
    const match = voices.find((v) => v.lang?.startsWith('en') && v.name.includes(kw));
    if (match) return match;
  }
  return voices.find((v) => v.lang?.startsWith('en')) || voices[0];
}

/**
 * Free Real-Time Voice Conversation Hook:
 * - Natural TTS via browser window.speechSynthesis (with onFinished callback)
 * - Live STT via Web Speech API SpeechRecognition (+ optional backend faster-whisper)
 * - Hands-free silence detection for real-time back-and-forth talking
 */
export function useVoiceControls(initialVoiceEnabled = true) {
  const [voiceEnabled, setVoiceEnabled] = useState(initialVoiceEnabled);
  const [autoSendOnPause, setAutoSendOnPause] = useState(true);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [voiceError, setVoiceError] = useState(null);
  const [capabilities, setCapabilities] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const recognitionRef = useRef(null);
  const streamRef = useRef(null);
  const silenceTimerRef = useRef(null);
  const transcriptRef = useRef('');
  const manualStopRef = useRef(false);

  useEffect(() => {
    interviewApi
      .getVoiceCapabilities()
      .then(setCapabilities)
      .catch(() => setCapabilities({ voice_mode_supported: true, backend_whisper_installed: false }));

    // Preload speechSynthesis voice list in Chrome/Edge
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.getVoices();
    }
  }, []);

  const clearSilenceTimer = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  }, []);

  const stopSpeaking = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speakText = useCallback((text, options = {}) => {
    const { onFinished, force = false } = options;
    if ((!voiceEnabled && !force) || !text) return;
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      setVoiceError('Browser text-to-speech is not supported in this browser.');
      return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const chosenVoice = pickNaturalEnglishVoice();
    if (chosenVoice) utterance.voice = chosenVoice;
    utterance.rate = 1.02;
    utterance.pitch = 1.0;

    let handledEnd = false;
    const handleDone = () => {
      if (handledEnd) return;
      handledEnd = true;
      setIsSpeaking(false);
      if (onFinished) onFinished();
    };

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = handleDone;
    utterance.onerror = () => {
      setIsSpeaking(false);
    };

    window.speechSynthesis.speak(utterance);
  }, [voiceEnabled]);

  const stopRecording = useCallback(() => {
    manualStopRef.current = true;
    clearSilenceTimer();
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore stop errors
      }
      recognitionRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setIsRecording(false);
  }, [clearSilenceTimer]);

  const startRecording = useCallback(
    async ({ onTranscriptChunk, onFinalTranscript, onAutoSubmit, silenceMs = 2400 }) => {
      setVoiceError(null);
      clearSilenceTimer();
      manualStopRef.current = false;
      transcriptRef.current = '';

      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

      // Only open MediaRecorder when backend faster-whisper is installed to avoid mic contention
      if (capabilities?.backend_whisper_installed && navigator.mediaDevices?.getUserMedia) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          streamRef.current = stream;
          chunksRef.current = [];
          const recorder = new MediaRecorder(stream);
          mediaRecorderRef.current = recorder;

          recorder.ondataavailable = (e) => {
            if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
          };

          recorder.onstop = async () => {
            const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' });
            if (blob.size > 0) {
              setIsTranscribing(true);
              try {
                const res = await interviewApi.transcribeAudio(blob);
                if (res?.transcript) onFinalTranscript?.(res.transcript);
              } catch {
                // Keep browser transcript if Whisper fails
              } finally {
                setIsTranscribing(false);
              }
            }
          };
          recorder.start(250);
        } catch (err) {
          setVoiceError(
            err?.name === 'NotAllowedError'
              ? 'Microphone permission denied. Allow mic access in your browser.'
              : `Microphone unavailable: ${err?.message || 'Unknown error'}`
          );
          setIsRecording(false);
          return;
        }
      }

      if (SpeechRec) {
        try {
          const rec = new SpeechRec();
          rec.continuous = true;
          rec.interimResults = true;
          rec.lang = 'en-US';
          let finalAccumulated = '';

          rec.onstart = () => setIsRecording(true);

          rec.onresult = (event) => {
            let interim = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
              const seg = event.results[i][0].transcript;
              if (event.results[i].isFinal) {
                finalAccumulated += seg + ' ';
              } else {
                interim += seg;
              }
            }
            const combined = (finalAccumulated + interim).trim();
            transcriptRef.current = combined;
            onTranscriptChunk?.(combined);

            if (autoSendOnPause && onAutoSubmit && combined.split(/\s+/).length >= 2) {
              clearSilenceTimer();
              silenceTimerRef.current = setTimeout(() => {
                const readyText = transcriptRef.current.trim();
                if (readyText && !manualStopRef.current) {
                  stopRecording();
                  onAutoSubmit(readyText);
                }
              }, silenceMs);
            }
          };

          rec.onerror = (event) => {
            if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
              setVoiceError('Microphone permission denied. Click the lock icon in your browser bar to allow mic access.');
              setIsRecording(false);
            } else if (event.error === 'audio-capture') {
              setVoiceError('No microphone detected. Check your Windows audio input device.');
              setIsRecording(false);
            }
          };

          rec.onend = () => {
            setIsRecording(false);
          };

          rec.start();
          recognitionRef.current = rec;
          setIsRecording(true);
        } catch (err) {
          setVoiceError(`Could not start speech recognition: ${err?.message || 'Unknown error'}`);
          setIsRecording(false);
        }
      } else if (!capabilities?.backend_whisper_installed) {
        setVoiceError(
          'Live speech recognition requires Google Chrome or Microsoft Edge. You can still type answers in Chat mode.'
        );
        setIsRecording(false);
      }
    },
    [capabilities, autoSendOnPause, clearSilenceTimer, stopRecording]
  );

  useEffect(() => {
    return () => {
      clearSilenceTimer();
      stopSpeaking();
      stopRecording();
    };
  }, [clearSilenceTimer, stopSpeaking, stopRecording]);

  return {
    voiceEnabled,
    setVoiceEnabled,
    autoSendOnPause,
    setAutoSendOnPause,
    isSpeaking,
    isRecording,
    isTranscribing,
    voiceError,
    setVoiceError,
    capabilities,
    speakText,
    stopSpeaking,
    startRecording,
    stopRecording,
  };
}
