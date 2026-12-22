import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";

beforeAll(() => {
  class RO { observe() {} unobserve() {} disconnect() {} }
  (globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO;
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  window.history.pushState({}, "", "/");
  vi.resetModules();
});

describe("baseline variant (H-02)", () => {
  it("shows only the level and the chart, with no navigation, banner or freshness information", async () => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    window.history.pushState({}, "", "/?variant=baseline");
    vi.resetModules();
    const { default: App } = await import("../App");
    const { container } = render(<App />);
    expect(screen.queryByRole("navigation")).toBeNull();
    expect(container.querySelector(".banner")).toBeNull();
    expect(screen.queryByText("Last Valid Reading")).toBeNull();
    expect(screen.queryByText("Device Status")).toBeNull();
    expect(container.querySelector(".kpi-v")?.textContent).toMatch(/\d/);
  });

  it("shows the full interface without the variant parameter", async () => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    vi.resetModules();
    const { default: App } = await import("../App");
    render(<App />);
    expect(screen.getByRole("navigation")).toBeTruthy();
    expect(screen.getByText("Last Valid Reading")).toBeTruthy();
  });
});
