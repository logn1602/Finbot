'use client';

import { useState, useRef, useCallback } from 'react';
import { createAudioRecorder, playAudioFromBase64 } from '@/lib/audio';
import type { AudioRecorder } from '@/lib/audio';
import { apiClient } from '@/lib/api-client';
import type { IntentDetail } from '@/types/chat';

export function useVoice() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<AudioRecorder | null>(null);

  const startRecording = useCallback(async () => {
    setError(null);
    try {
      const recorder = createAudioRecorder();
      recorderRef.current = recorder;
      await recorder.start();
      setIsRecording(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to start recording',
      );
    }
  }, []);

  const stopAndSend = useCallback(
    async (
      onMessage: (
        userText: string,
        botText: string,
        intent: IntentDetail,
        audioBase64: string,
      ) => void,
    ) => {
      setError(null);

      if (!recorderRef.current) {
        setError('No active recorder');
        return;
      }

      try {
        const blob = await recorderRef.current.stop();
        setIsRecording(false);
        setIsProcessing(true);

        const response = await apiClient.converse(blob);
        const userText = response?.user_text ?? '🎤 Voice message';
        const botText = response?.text_response ?? 'No response';
        const intent = response?.intent ?? { intent: 'unknown', confidence: 0 };
        const audio = response?.audio_base64 ?? '';

        onMessage(userText, botText, intent, audio);

        if (audio) {
          playAudioFromBase64(audio);
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : 'Voice processing failed',
        );
      } finally {
        setIsProcessing(false);
        recorderRef.current = null;
      }
    },
    [],
  );

  return { isRecording, isProcessing, error, startRecording, stopAndSend };
}
