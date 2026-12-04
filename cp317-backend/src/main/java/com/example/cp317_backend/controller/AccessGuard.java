package com.devtiro.task.controller;

import com.devtiro.task.domain.dto.IpAddress;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.util.List;
import java.util.Set;

/**
 * The owner's API has no login, so only the app on this computer may use it.
 * Everyone else can reach only the join page, the helper and their own device's data.
 */
@Component
public class AccessGuard extends OncePerRequestFilter {

    private static final Set<String> PUBLIC = Set.of(
            "/join.html", "/helper.sh", "/api/v1/join", "/api/v1/report", "/api/v1/me",
            "/api/v1/installer", "/api/v1/installer/available");
    private static final List<String> FORWARDING = List.of("Forwarded", "X-Forwarded-For", "X-Real-Ip", "Cf-Connecting-Ip");
    private static final Set<String> LOCAL_NAMES = Set.of("localhost", "127.0.0.1", "[::1]", "::1");

    /** No proxy or tunnel in between. */
    static boolean isDirect(HttpServletRequest request) {
        return FORWARDING.stream().allMatch(header -> request.getHeader(header) == null);
    }

    /** The app on this computer: not a proxy, not a web page (Origin), not a renamed host (DNS rebinding). */
    static boolean isOwner(HttpServletRequest request) {
        return isDirect(request)
                && request.getHeader("Origin") == null
                && LOCAL_NAMES.contains(request.getServerName())
                && isLoopback(request.getRemoteAddr());
    }

    private static boolean isLoopback(String address) {
        try {
            return InetAddress.getByName(address).isLoopbackAddress(); // a literal address, so no lookup
        } catch (UnknownHostException e) {
            return false;
        }
    }

    /** The visitor's address, as reported by a proxy if there is one. */
    static String clientIp(HttpServletRequest request) {
        String ip = request.getHeader("Cf-Connecting-Ip");
        String forwardedFor = request.getHeader("X-Forwarded-For");
        if (ip == null && forwardedFor != null) {
            ip = forwardedFor.split(",")[0].trim();
        }
        if (ip == null) {
            ip = request.getRemoteAddr();
        }
        ip = ip.split("%")[0]; // drop an IPv6 zone such as %en0
        return IpAddress.isValid(ip) ? ip : "0.0.0.0";
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        // exact match only: anything unusual is treated as the owner's API and refused
        if (PUBLIC.contains(request.getRequestURI()) || isOwner(request)) {
            chain.doFilter(request, response);
        } else {
            response.sendError(HttpServletResponse.SC_NOT_FOUND);
        }
    }
}
