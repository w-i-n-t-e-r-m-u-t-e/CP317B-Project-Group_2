package com.devtiro.task.controller;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class AccessGuardTests {

	private MockHttpServletRequest request(String host, String from) {
		MockHttpServletRequest request = new MockHttpServletRequest();
		request.setServerName(host);
		request.setRemoteAddr(from);
		return request;
	}

	@Test
	void onlyTheAppOnThisComputerIsTheOwner() {
		assertTrue(AccessGuard.isOwner(request("localhost", "127.0.0.1")));
		assertTrue(AccessGuard.isOwner(request("localhost", "0:0:0:0:0:0:0:1")));
		assertFalse(AccessGuard.isOwner(request("192.168.1.5", "192.168.1.9")));
		assertFalse(AccessGuard.isOwner(request("evil.test", "127.0.0.1"))); // DNS rebinding

		MockHttpServletRequest tunnelled = request("localhost", "127.0.0.1");
		tunnelled.addHeader("X-Forwarded-For", "1.2.3.4");
		assertFalse(AccessGuard.isOwner(tunnelled));

		MockHttpServletRequest webPage = request("localhost", "127.0.0.1");
		webPage.addHeader("Origin", "http://evil.test");
		assertFalse(AccessGuard.isOwner(webPage));
	}

	@Test
	void clientAddressIgnoresJunk() {
		MockHttpServletRequest request = request("x", "fe80::1%en0");
		assertEquals("fe80::1", AccessGuard.clientIp(request));
		request.addHeader("X-Forwarded-For", "not-an-ip, 1.2.3.4");
		assertEquals("0.0.0.0", AccessGuard.clientIp(request));
	}
}
