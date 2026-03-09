import { clearAccessToken, getAccessToken, setAccessToken } from "@/lib/session";

describe("session", () => {
  it("stores and clears the access token", () => {
    setAccessToken("token-123");
    expect(getAccessToken()).toBe("token-123");

    clearAccessToken();
    expect(getAccessToken()).toBeNull();
  });
});
