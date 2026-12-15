package com.documind.backend.workspace;

import com.documind.backend.audit.AuditLogService;
import com.documind.backend.chat.ChatMessageRepository;
import com.documind.backend.chat.ChatService;
import com.documind.backend.chat.ChatSessionRepository;
import com.documind.backend.chat.MessageCitationRepository;
import com.documind.backend.chat.dto.AskQuestionRequest;
import com.documind.backend.common.exception.ForbiddenOperationException;
import com.documind.backend.document.AiServiceClient;
import com.documind.backend.document.DocumentChunkVectorRepository;
import com.documind.backend.document.DocumentRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class WorkspaceIsolationTest {

    @Mock
    private WorkspaceRepository workspaceRepository;

    @Mock
    private WorkspaceMemberRepository memberRepository;

    @Mock
    private ChatSessionRepository sessionRepository;

    @Mock
    private ChatMessageRepository messageRepository;

    @Mock
    private MessageCitationRepository citationRepository;

    @Mock
    private DocumentRepository documentRepository;

    @Mock
    private DocumentChunkVectorRepository vectorRepository;

    @Mock
    private AiServiceClient aiServiceClient;

    @Mock
    private AuditLogService auditLogService;

    private ChatService chatService;

    @BeforeEach
    void setUp() {
        WorkspaceAuthorizationService authzService =
                new WorkspaceAuthorizationService(workspaceRepository, memberRepository);
        chatService = new ChatService(
                sessionRepository,
                messageRepository,
                citationRepository,
                documentRepository,
                vectorRepository,
                aiServiceClient,
                authzService,
                auditLogService
        );
    }

    @Test
    void userInWorkspaceA_cannotRetrieveOrAskQuestionsAgainstWorkspaceB() {
        UUID workspaceB = UUID.randomUUID();
        UUID userA = UUID.randomUUID();
        UUID sessionInB = UUID.randomUUID();

        when(workspaceRepository.existsById(workspaceB)).thenReturn(true);
        when(memberRepository.findByIdWorkspaceIdAndIdUserId(workspaceB, userA)).thenReturn(Optional.empty());

        AskQuestionRequest req = new AskQuestionRequest("What is the confidential termination penalty?", 5, List.of());

        assertThrows(ForbiddenOperationException.class,
                () -> chatService.askQuestion(workspaceB, sessionInB, userA, req));

        // Verify neither vector/hybrid search nor AI inference is ever invoked for unauthorized workspace
        verifyNoInteractions(vectorRepository);
        verifyNoInteractions(aiServiceClient);
    }
}