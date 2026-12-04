package com.documind.backend.auth;

import com.documind.backend.audit.AuditLogService;
import com.documind.backend.auth.dto.AuthResponse;
import com.documind.backend.auth.dto.LoginRequest;
import com.documind.backend.auth.dto.RegisterRequest;
import com.documind.backend.common.exception.ConflictException;
import com.documind.backend.user.User;
import com.documind.backend.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private RefreshTokenRepository refreshTokenRepository;

    @Mock
    private JwtService jwtService;

    @Mock
    private AuditLogService auditLogService;

    private PasswordEncoder passwordEncoder;
    private AuthService authService;

    @BeforeEach
    void setUp() {
        passwordEncoder = new BCryptPasswordEncoder();
        authService = new AuthService(
                userRepository, refreshTokenRepository, passwordEncoder, jwtService, auditLogService);
    }

    @Test
    void register_allowsAnyNewUser_andHashesPassword() {
        RegisterRequest req = new RegisterRequest("alice@example.com", "StrongPass123!", "Alice");
        when(userRepository.existsByEmailIgnoreCase("alice@example.com")).thenReturn(false);
        when(userRepository.save(any(User.class))).thenAnswer(inv -> inv.getArgument(0));
        when(jwtService.generateOpaqueRefreshToken()).thenReturn("raw-refresh-token");
        when(jwtService.hashToken("raw-refresh-token")).thenReturn("hashed-refresh-token");
        when(jwtService.getRefreshTokenExpiry()).thenReturn(Instant.now().plusSeconds(3600));
        when(jwtService.generateAccessToken(any(User.class))).thenReturn("jwt-access-token");
        when(jwtService.getAccessTokenExpiresInSeconds()).thenReturn(900L);

        AuthResponse response = authService.register(req);

        assertEquals("jwt-access-token", response.accessToken());
        assertEquals("alice@example.com", response.user().email());
        verify(userRepository).save(argThat(u -> !u.getPasswordHash().equals("StrongPass123!")));
    }

    @Test
    void register_throwsConflict_whenEmailExists() {
        when(userRepository.existsByEmailIgnoreCase("dup@example.com")).thenReturn(true);
        assertThrows(ConflictException.class,
                () -> authService.register(new RegisterRequest("dup@example.com", "StrongPass123!", "Dup")));
    }

    @Test
    void login_rejectsInvalidPassword() {
        User user = new User(UUID.randomUUID(), "bob@example.com", passwordEncoder.encode("CorrectPass1!"), "Bob");
        when(userRepository.findByEmailIgnoreCase("bob@example.com")).thenReturn(Optional.of(user));

        assertThrows(BadCredentialsException.class,
                () -> authService.login(new LoginRequest("bob@example.com", "WrongPass1!")));
    }
}