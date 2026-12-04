import { describe, it, expect, vi, beforeEach } from "vitest";
import { api, getToken, setToken } from "./api";

describe("DocuMind API Client", () => {
  beforeEach(() => {
    const store: Record<string, string> = {};
    vi.stubGlobal("localStorage", {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v; },
      removeItem: (k: string) => { delete store[k]; },
    });
    vi.restoreAllMocks();
  });

  it("sends displayName when registering a new user", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => ({
        accessToken: "tok-123",
        refreshToken: "ref-123",
        user: { id: "u1", email: "new@example.com", displayName: "New User" },
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await api.register("New User", "new@example.com", "Password123!");

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0];
    expect(JSON.parse(init.body)).toEqual({
      displayName: "New User",
      email: "new@example.com",
      password: "Password123!",
    });
  });

  it("surfaces backend field validationErrors clearly", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 400,
        json: async () => ({
          message: "Request validation failed",
          validationErrors: { password: "Password must be between 8 and 128 characters" },
        }),
      })
    );

    await expect(api.register("User", "u@example.com", "short")).rejects.toThrow(
      "Password must be between 8 and 128 characters"
    );
  });

  it("persists and clears bearer tokens", () => {
    expect(getToken()).toBeNull();
    setToken("abc.def.ghi");
    expect(getToken()).toBe("abc.def.ghi");
    setToken(null);
    expect(getToken()).toBeNull();
  });
});