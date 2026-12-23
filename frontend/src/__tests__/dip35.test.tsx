import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import App from "../App";

beforeAll(() => {
  class RO { observe() {} unobserve() {} disconnect() {} }
  (globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO;
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
});

describe("DIP-35 responsive 360px and keyboard checks (VT-17)", () => {
  it("never hides the .mode badge on narrow mobile screens in styles.css", () => {
    const css = readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8");
    const mobileIdx = css.indexOf("@media (max-width: 1060px)");
    const mobileCss = css.slice(mobileIdx);
    expect(mobileCss).not.toMatch(/\.mode[^{]*\{[^}]*display\s*:\s*none/);
  });

  it("exposes skip link, focusable navigation controls, and mode badge in DOM", () => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    render(<App />);
    const skip = screen.getByRole("link", { name: /skip to main content/i });
    expect(skip.getAttribute("href")).toBe("#main");
    expect(screen.getByText("Demo / Mock Data")).toBeTruthy();

    const settingsBtn = screen.getByRole("button", { name: "Threshold Settings" });
    settingsBtn.focus();
    expect(document.activeElement).toBe(settingsBtn);
    fireEvent.click(settingsBtn);
    expect(settingsBtn.getAttribute("aria-current")).toBe("page");
  });
});
