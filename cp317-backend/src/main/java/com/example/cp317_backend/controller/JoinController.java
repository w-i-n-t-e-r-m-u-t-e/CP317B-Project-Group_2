package com.devtiro.task.controller;

import com.devtiro.task.domain.dto.ErrorDto;
import com.devtiro.task.domain.entity.Device;
import com.devtiro.task.domain.entity.DeviceStatus;
import com.devtiro.task.domain.entity.Invite;
import com.devtiro.task.repository.DeviceRepository;
import com.devtiro.task.repository.InviteRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import org.hibernate.validator.constraints.Length;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.HexFormat;
import java.util.Map;
import java.util.UUID;

/** Invite links, consent, and devices reporting their own version. */
@RestController
@RequestMapping("/api/v1")
public class JoinController {

    private static final Duration INVITE_LIFETIME = Duration.ofDays(7);
    private static final SecureRandom RANDOM = new SecureRandom();

    public record InviteRequest(@Length(max = 40, message = "Keep the label under 40 characters") String label,
                                UUID deviceId) {
    }

    public record JoinRequest(
            @NotBlank(message = "This link is incomplete") String invite,
            @NotBlank(message = "Enter a device name")
            @Length(max = 25, message = "Device name must be 25 characters or less") String name,
            @Length(max = 30, message = "System must be 30 characters or less") String type,
            @Length(max = 30, message = "Version must be 30 characters or less") String version,
            @Pattern(regexp = "phone|computer", message = "Unknown kind of device") String kind,
            @AssertTrue(message = "Tick the box to agree first") boolean consent) {
    }

    public record ReportRequest(
            @Length(max = 30, message = "System must be 30 characters or less") String type,
            @NotBlank(message = "Version is required")
            @Length(max = 30, message = "Version must be 30 characters or less") String version) {
    }

    public record Me(String name, String type, String version, Instant lastSeen) {
    }

    // built by the app (utils/installer.py) for this computer's current address
    private static final Path MAC_INSTALLER = Path.of("public", "downloads", "DeviceManager-mac.pkg");

    private final DeviceRepository devices;
    private final InviteRepository invites;

    public JoinController(DeviceRepository devices, InviteRepository invites) {
        this.devices = devices;
        this.invites = invites;
    }

    /** Owner only (see AccessGuard): a new one-time link. The secret is shown once and never stored. */
    @PostMapping("/invites")
    public ResponseEntity<?> invite(@Valid @RequestBody InviteRequest body) {
        if (body.deviceId() != null && !devices.existsById(body.deviceId())) {
            return error(HttpStatus.NOT_FOUND, "That device is not in the list any more");
        }
        String token = newToken();
        Invite invite = new Invite();
        invite.setTokenHash(hash(token));
        invite.setLabel(body.label());
        invite.setDeviceId(body.deviceId());
        invite.setCreatedAt(Instant.now());
        invites.save(invite);
        return ResponseEntity.ok(Map.of("token", token));
    }

    @PostMapping("/join")
    @Transactional
    public ResponseEntity<?> join(@Valid @RequestBody JoinRequest body, HttpServletRequest request) {
        Invite invite = invites.findByTokenHash(hash(body.invite())).orElse(null);
        if (invite == null || invite.getUsedAt() != null
                || invite.getCreatedAt().plus(INVITE_LIFETIME).isBefore(Instant.now())) {
            return error(HttpStatus.GONE, "This link has expired or was already used. Ask for a new one.");
        }
        invite.setUsedAt(Instant.now());

        String ip = AccessGuard.clientIp(request);
        String name = body.name().trim();
        // on the same network, take over the entry a scan already made for this address,
        // but never this computer's own entry (the owner trying the link on it)
        boolean sameNetwork = AccessGuard.isDirect(request) && !request.getRemoteAddr().equals(request.getLocalAddr());
        // a link made for a device in the list fills in that device, keeping the name the owner knows it by
        Device tied = invite.getDeviceId() == null ? null : devices.findById(invite.getDeviceId()).orElse(null);
        Device device = tied != null ? tied : !sameNetwork ? null : devices.findAll().stream()
                .filter(d -> ip.equals(d.getIp()) && (d.getTokenHash() == null || name.equals(d.getDeviceName())))
                .findFirst().orElse(null);
        if (device == null) {
            device = new Device(null, ip, name, DeviceStatus.UPDATED, "unknown", Instant.now(), null);
        }
        if (tied == null) {
            device.setDeviceName(name);
        }
        device.setIp(ip);
        if (hasText(body.type())) {
            device.setDeviceType(body.type().trim());
        }
        if (hasText(body.version())) {
            device.setDeviceVersion(body.version().trim());
        }
        device.setTrust("MINE"); // the owner invited them, so the owner looks after it
        device.setSource(body.kind() == null ? "phone" : body.kind());
        String token = newToken();
        device.setTokenHash(hash(token));
        device.setConsentedAt(Instant.now());
        device.setLastSeen(Instant.now());
        devices.save(device);
        return ResponseEntity.ok(Map.of("token", token));
    }

    @PostMapping("/report")
    public ResponseEntity<?> report(@RequestHeader(value = "Authorization", required = false) String authorization,
                                    @Valid @RequestBody ReportRequest body, HttpServletRequest request) {
        Device device = holder(authorization);
        if (device == null) {
            return error(HttpStatus.UNAUTHORIZED, "This device is not connected any more");
        }
        if (hasText(body.type())) {
            device.setDeviceType(body.type().trim());
        }
        device.setDeviceVersion(body.version().trim());
        device.setIp(AccessGuard.clientIp(request));
        device.setLastSeen(Instant.now());
        devices.save(device);
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/me")
    public ResponseEntity<?> me(@RequestHeader(value = "Authorization", required = false) String authorization) {
        Device device = holder(authorization);
        if (device == null) {
            return error(HttpStatus.UNAUTHORIZED, "This device is not connected any more");
        }
        return ResponseEntity.ok(new Me(device.getDeviceName(), device.getDeviceType(),
                device.getDeviceVersion(), device.getLastSeen()));
    }

    /** Stop sharing: deletes everything stored about this device. */
    @DeleteMapping("/me")
    public ResponseEntity<?> forget(@RequestHeader(value = "Authorization", required = false) String authorization) {
        Device device = holder(authorization);
        if (device != null) {
            devices.delete(device);
        }
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/installer/available")
    public Map<String, Boolean> installerAvailable() {
        return Map.of("mac", Files.isRegularFile(MAC_INSTALLER));
    }

    /**
     * The Mac installer, only for a device that has just agreed (its code comes in a form post, not the address).
     * It contains the key that lets a computer join this network's Fleet, so it is not handed out to anyone.
     */
    @PostMapping(path = "/installer", consumes = MediaType.APPLICATION_FORM_URLENCODED_VALUE)
    public ResponseEntity<?> installer(@RequestParam("token") String token) {
        if (holder("Bearer " + token) == null) {
            return error(HttpStatus.UNAUTHORIZED, "This link has expired. Ask for a new one.");
        }
        if (!Files.isRegularFile(MAC_INSTALLER)) {
            return error(HttpStatus.NOT_FOUND, "The Mac installer is not ready. Ask the person who invited you to try again.");
        }
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"DeviceManager-mac.pkg\"")
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .body(new FileSystemResource(MAC_INSTALLER));
    }

    private Device holder(String authorization) {
        if (authorization == null || !authorization.startsWith("Bearer ")) {
            return null;
        }
        return devices.findByTokenHash(hash(authorization.substring(7).trim())).orElse(null);
    }

    private static boolean hasText(String text) {
        return text != null && !text.isBlank();
    }

    private static String newToken() {
        byte[] bytes = new byte[32];
        RANDOM.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    static String hash(String token) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(token.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    private static ResponseEntity<ErrorDto> error(HttpStatus status, String message) {
        return ResponseEntity.status(status).body(new ErrorDto(message));
    }
}
