package com.documind.backend.workspace;

import com.documind.backend.common.exception.ForbiddenOperationException;
import com.documind.backend.common.exception.ResourceNotFoundException;
import com.documind.backend.user.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class WorkspaceAuthorizationServiceTest {

    @Mock
    private WorkspaceRepository workspaceRepository;

    @Mock
    private WorkspaceMemberRepository memberRepository;

    private WorkspaceAuthorizationService authzService;

    @BeforeEach
    void setUp() {
        authzService = new WorkspaceAuthorizationService(workspaceRepository, memberRepository);
    }

    @Test
    void requireRole_throwsNotFound_whenWorkspaceMissing() {
        UUID wsId = UUID.randomUUID();
        UUID userId = UUID.randomUUID();
        when(workspaceRepository.existsById(wsId)).thenReturn(false);

        assertThrows(ResourceNotFoundException.class,
                () -> authzService.requireRole(wsId, userId, WorkspaceRole.VIEWER));
    }

    @Test
    void requireRole_throwsForbidden_whenUserNotMember() {
        UUID wsId = UUID.randomUUID();
        UUID userId = UUID.randomUUID();
        when(workspaceRepository.existsById(wsId)).thenReturn(true);
        when(memberRepository.findByIdWorkspaceIdAndIdUserId(wsId, userId)).thenReturn(Optional.empty());

        assertThrows(ForbiddenOperationException.class,
                () -> authzService.requireRole(wsId, userId, WorkspaceRole.VIEWER));
    }

    @Test
    void requireRole_blocksViewerFromReviewerActions_andAllowsAdmin() {
        UUID wsId = UUID.randomUUID();
        UUID viewerId = UUID.randomUUID();
        UUID adminId = UUID.randomUUID();

        Workspace ws = new Workspace(wsId, "Legal Review", "Desc", adminId);
        User viewer = new User(viewerId, "viewer@example.com", "hash", "Viewer");
        User admin = new User(adminId, "admin@example.com", "hash", "Admin");

        when(workspaceRepository.existsById(wsId)).thenReturn(true);
        when(memberRepository.findByIdWorkspaceIdAndIdUserId(wsId, viewerId))
                .thenReturn(Optional.of(new WorkspaceMember(ws, viewer, WorkspaceRole.VIEWER)));
        when(memberRepository.findByIdWorkspaceIdAndIdUserId(wsId, adminId))
                .thenReturn(Optional.of(new WorkspaceMember(ws, admin, WorkspaceRole.ADMIN)));

        assertThrows(ForbiddenOperationException.class,
                () -> authzService.requireRole(wsId, viewerId, WorkspaceRole.REVIEWER));

        WorkspaceMember result = authzService.requireRole(wsId, adminId, WorkspaceRole.REVIEWER);
        assertEquals(WorkspaceRole.ADMIN, result.getRole());
    }
}