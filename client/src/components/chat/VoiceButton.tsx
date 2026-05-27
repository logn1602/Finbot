'use client';

import { useVoice } from '@/hooks/useVoice';
import { Spinner } from '@/components/ui/Spinner';
import type { IntentDetail } from '@/types/chat';

interface VoiceButtonProps {
  onResult: (
    userText: string,
    botText: string,
    intent: IntentDetail,
    audioBase64: string,
  ) => void;
  disabled: boolean;
}

export function VoiceButton({ onResult, disabled }: VoiceButtonProps) {
  const { isRecording, isProcessing, startRecording, stopAndSend } = useVoice();

  const handlePress = () => {
    if (disabled || isProcessing) return;

    if (isRecording) {
      stopAndSend(onResult);
    } else {
      startRecording();
    }
  };

  return (
    <button
      type="button"
      onClick={handlePress}
      disabled={disabled || isProcessing}
      className={`relative flex items-center justify-center min-h-[44px] min-w-[44px] w-11 h-11 rounded-full transition-colors shrink-0 ${
        isRecording
          ? 'bg-danger text-white animate-mic-pulse'
          : 'bg-accent text-on-accent'
      } disabled:opacity-40`}
      aria-label={isRecording ? 'Stop recording' : 'Start recording'}
    >
      {isProcessing ? (
        <Spinner size="sm" className="text-on-accent" />
      ) : isRecording ? (
        /* Stop icon */
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="currentColor"
        >
          <rect x="6" y="6" width="12" height="12" rx="2" />
        </svg>
      ) : (
        /* Mic icon */
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <rect x="9" y="2" width="6" height="11" rx="3" />
          <path d="M5 10a7 7 0 0 0 14 0" />
          <line x1="12" y1="17" x2="12" y2="21" />
          <line x1="8" y1="21" x2="16" y2="21" />
        </svg>
      )}
    </button>
  );
}
