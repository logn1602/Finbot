'use client';

import { useState, useEffect, useCallback } from 'react';
import { apiClient } from '@/lib/api-client';
import type { ChatMessage, ChatResponse } from '@/types/chat';

const STORAGE_KEY = 'finbot-messages';

function loadMessages(): ChatMessage[] {
  if (typeof window === 'undefined') return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as ChatMessage[];
    // Rehydrate Date objects
    return parsed.map((m) => ({ ...m, timestamp: new Date(m.timestamp) }));
  } catch {
    return [];
  }
}

function persistMessages(messages: ChatMessage[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  } catch {
    // Storage full or unavailable -- silently ignore
  }
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages());
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Persist whenever messages change
  useEffect(() => {
    persistMessages(messages);
  }, [messages]);

  const sendMessage = useCallback(
    async (text: string): Promise<ChatResponse | undefined> => {
      setError(null);

      const userMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'user',
        text,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);

      try {
        const response = await apiClient.chat(text);

        const assistantMessage: ChatMessage = {
          id: crypto.randomUUID(),
          role: 'assistant',
          text: response.response_text,
          timestamp: new Date(),
          intent: response.intent,
          actionTaken: response.action_taken,
        };

        setMessages((prev) => [...prev, assistantMessage]);
        return response;
      } catch (err) {
        const errorText =
          err instanceof Error ? err.message : 'Something went wrong';
        setError(errorText);

        const errorMessage: ChatMessage = {
          id: crypto.randomUUID(),
          role: 'assistant',
          text: `Sorry, something went wrong: ${errorText}`,
          timestamp: new Date(),
        };

        setMessages((prev) => [...prev, errorMessage]);
        return undefined;
      } finally {
        setIsLoading(false);
      }
    },
    [],
  );

  const clearMessages = useCallback(() => {
    setMessages([]);
    localStorage.removeItem(STORAGE_KEY);
  }, []);

  return { messages, isLoading, error, sendMessage, clearMessages, setMessages };
}
