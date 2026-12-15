package com.documind.backend.chat.dto;

import com.documind.backend.document.AiServiceClient;

public record ChatTurnResponse(
        ChatMessageResponse userMessage,
        ChatMessageResponse assistantMessage,
        AiServiceClient.AgentTraceItem agentTrace
) {
    public ChatTurnResponse(ChatMessageResponse userMessage, ChatMessageResponse assistantMessage) {
        this(userMessage, assistantMessage, null);
    }
}