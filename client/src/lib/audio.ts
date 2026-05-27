function getSupportedMimeType(): string {
  if (typeof MediaRecorder !== 'undefined') {
    if (MediaRecorder.isTypeSupported('audio/webm')) return 'audio/webm';
    if (MediaRecorder.isTypeSupported('audio/ogg')) return 'audio/ogg';
  }
  return 'audio/webm'; // default fallback
}

export interface AudioRecorder {
  start: () => Promise<void>;
  stop: () => Promise<Blob>;
  isRecording: boolean;
}

export function createAudioRecorder(): AudioRecorder {
  let mediaRecorder: MediaRecorder | null = null;
  let stream: MediaStream | null = null;
  let chunks: Blob[] = [];
  let recording = false;

  const recorder: AudioRecorder = {
    get isRecording() {
      return recording;
    },

    async start() {
      if (recording) return;

      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = getSupportedMimeType();
      mediaRecorder = new MediaRecorder(stream, { mimeType });
      chunks = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };

      mediaRecorder.start();
      recording = true;
    },

    stop(): Promise<Blob> {
      return new Promise((resolve, reject) => {
        if (!mediaRecorder || !recording) {
          reject(new Error('Not currently recording'));
          return;
        }

        mediaRecorder.onstop = () => {
          const mimeType = mediaRecorder?.mimeType ?? 'audio/webm';
          const blob = new Blob(chunks, { type: mimeType });
          chunks = [];
          recording = false;

          // Stop all tracks to release the microphone
          stream?.getTracks().forEach((track) => track.stop());
          stream = null;
          mediaRecorder = null;

          resolve(blob);
        };

        mediaRecorder.onerror = (event) => {
          recording = false;
          reject(event);
        };

        mediaRecorder.stop();
      });
    },
  };

  return recorder;
}

export function playAudioFromBase64(base64: string): void {
  const dataUri = `data:audio/mp3;base64,${base64}`;
  const audio = new Audio(dataUri);
  audio.play();
}
