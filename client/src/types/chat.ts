export interface ChatRequest {
  message: string;
  language?: string;
}

export interface IntentDetail {
  intent: string;
  entities: Record<string, any>;
  confidence: number;
  time_scope: string;
  language: string;
}

export interface GuardrailReport {
  passed: boolean;
  pii_redacted: boolean;
  injection_blocked: boolean;
  scope_blocked: boolean;
  abuse_blocked: boolean;
  rate_limited: boolean;
}

export interface RAGDetail {
  chunks_retrieved: number;
  topics: string[];
  retrieval_latency_ms: number;
}

export interface ChatResponse {
  response_text: string;
  intent: IntentDetail;
  guardrails: GuardrailReport;
  rag: RAGDetail | null;
  action_taken: string | null;
  latency_ms: number;
}

export interface STTResponse {
  text: string;
  detected_language: string;
  latency_ms: number;
}

export interface TTSRequest {
  text: string;
  language: string;
}

export interface TTSResponse {
  audio_base64: string;
  voice_used: string;
  latency_ms: number;
}

export interface ConverseResponse {
  user_text: string;
  text_response: string;
  audio_base64: string;
  intent: IntentDetail;
  detected_language: string;
  latency_ms: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  timestamp: Date;
  intent?: IntentDetail;
  actionTaken?: string | null;
}
