import { useCallback, useEffect, useRef, useState } from 'react';
import { interviewApi } from '../api/client';

/**
 * Optional 100% free local voice controls:
 * - TTS via browser window.speechSynthesis
 * - STT via browser SpeechRecognition + MediaRecorder (+ optional backend faster-whisper)
 */
export function useVoiceControls() {
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [voiceError, setVoiceError] = useState(null);
  const [capabilities, setCapabilities] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const recognitionRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    interviewApi
      .getVoiceCapabilities()
      .then(setCapabilities)
      .catch(() => setCapabilities({ voice_mode_supported: true, backend_whisper_installed: false }));
  }, []);

  const stopSpeaking = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speakText = useCallback(
    (text) => {
      if (!voiceEnabled || !text) return;
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
        setVoiceError('Browser text-to-speech is not supported in this browser.');
        return;
      }
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);
      window.speechSynthesis.speak(utterance);
    },
    [voiceEnabled]
  );

  const stopRecording = useCallback(() => {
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
  }, []);

  const startRecording = useCallback(
    async ({ onTranscriptChunk, onFinalTranscript }) => {
      setVoiceError(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setVoiceError(
          'Microphone recording is unavailable in this browser. Please type your answer below.'
        );
        return;
      }

      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        chunksRef.current = [];

        const recorder = new MediaRecorder(stream);
        mediaRecorderRef.current = recorder;

        recorder.ondataavailable = (e) => {
          if (e.data && e.data.size > 0) {
            chunksRef.current.push(e.data);
          }
        };

        recorder.onstop = async () => {
          const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' });
          if (capabilities?.backend_whisper_installed && blob.size > 0) {
            setIsTranscribing(true);
            try {
              const res = await interviewApi.transcribeAudio(blob);
              if (res?.transcript) {
                onFinalTranscript(res.transcript);
              }
            } catch {
              // Keep browser live transcription if backend Whisper fails
            } finally {
              setIsTranscribing(false);
            }
          }
        };

        recorder.start(250);
        setIsRecording(true);

        // Live browser SpeechRecognition preview (free, built into Edge & Chrome)
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRec) {
          const rec = new SpeechRec();
          rec.continuous = true;
          rec.interimResults = true;
          rec.lang = 'en-US';
          let finalAccumulated = '';

          rec.onresult = (event) => {
            let interim = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
              const transcript = event.results[i][0].transcript;
              if (event.results[i].isFinal) {
                finalAccumulated += transcript + ' ';
              } else {
                interim += transcript;
              }
            }
            onTranscriptChunk((finalAccumulated + interim).trim());
          };

          rec.onerror = (event) => {
            if (event.error === 'not-allowed') {
              setVoiceError('Microphone permission denied. Allow mic access or use text input.');
            }
          };

          rec.start();
          recognitionRef.current = rec;
        } else if (!capabilities?.backend_whisper_installed) {
          setVoiceError(
            'Audio recorded, but live SpeechRecognition is only available in Chrome/Edge (or install optional faster-whisper on backend).'
          );
        }
      } catch (err) {
        setVoiceError(
          err?.name === 'NotAllowedError'
            ? 'Microphone permission was denied. Please enable mic permissions or type your answer.'
            : `Could not access microphone: ${err?.message || 'Unknown error'}`
        );
        setIsRecording(false);
      }
    },
    [capabilities]
  );

  useEffect(() => {
    return () => {
      stopSpeaking();
      stopRecording();
    };
  }, [stopSpeaking, stopRecording]);

  return {
    voiceEnabled,
    setVoiceEnabled,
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
