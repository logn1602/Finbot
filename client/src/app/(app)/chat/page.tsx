'use client';

import { useCallback } from 'react';
import { useChat } from '@/hooks/useChat';
import { useToast } from '@/providers/ToastProvider';
import { MessageList } from '@/components/chat/MessageList';
import { ChatInput } from '@/components/chat/ChatInput';
import { VoiceButton } from '@/components/chat/VoiceButton';
import { SuggestionChips } from '@/components/chat/SuggestionChips';
import type { ChatMessage, IntentDetail } from '@/types/chat';

export default function ChatPage() {
  const { messages, isLoading, sendMessage, setMessages } = useChat();
  const { showToast } = useToast();

  const handleSend = useCallback(
    async (text: string) => {
      const response = await sendMessage(text);
      if (response?.action_taken) {
        showToast(`✓ ${response.action_taken}`, 'success');
      }
    },
    [sendMessage, showToast],
  );

  const handleVoiceResult = useCallback(
    (
      userText: string,
      botText: string,
      intent: IntentDetail,
      audioBase64: string,
    ) => {
      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'user',
        text: userText,
        timestamp: new Date(),
      };

      const botMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        text: botText,
        timestamp: new Date(),
        intent,
      };

      setMessages((prev) => [...prev, userMsg, botMsg]);
    },
    [setMessages],
  );

  return (
    <div className="flex flex-col h-[calc(100vh-7rem)]">
      {/* Messages — 7rem = 3rem header + 4rem bottom nav */}
      <MessageList messages={messages} isLoading={isLoading} />

      {/* Bottom controls */}
      <div className="border-t border-border bg-bg pb-safe">
        {messages.length === 0 && (
          <div className="pt-2">
            <SuggestionChips onSelect={handleSend} />
          </div>
        )}

        <div className="flex items-center gap-2 px-4 py-3">
          <ChatInput onSend={handleSend} disabled={isLoading} />
          <VoiceButton
            onResult={handleVoiceResult}
            disabled={isLoading}
          />
        </div>
      </div>
    </div>
  );
}
