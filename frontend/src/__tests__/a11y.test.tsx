import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import axe from "axe-core";
import App from "../App";
import { Banner } from "../components/StatusBadge";
import type { Condition } from "../types/telemetry";

beforeAll(() => {
  class RO { observe() {} unobserve() {} disconnect() {} }
  (globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO;
  Element.prototype.scrollIntoView = () => {};
  HTMLCanvasElement.prototype.getContext = (() => null) as unknown as HTMLCanvasElement["getContext"];
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
});

const audit = async (container: Element) => {
  const result = await axe.run(container, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    rules: { "color-contrast": { enabled: false }, region: { enabled: false } }
  });
  return result.violations.map(v => `${v.id}: ${v.help} (${v.nodes.map(n => n.target.join(" ")).join("; ")})`);
};

const PAGES = ["Dashboard", "History", "Events", "Device Status", "Threshold Settings"];

describe("axe structural checks (VT-17)", () => {
  it.each(PAGES)("%s has no WCAG A/AA violations in demo mode", async name => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    const { container } = render(<App />);
    fireEvent.click(screen.getByRole("button", { name }));
    expect(await audit(container)).toEqual([]);
  });

  it("shows server unavailable instead of demo data or Online when API and demo flag are unset", async () => {
    vi.stubEnv("VITE_DEMO_MODE", "false");
    const { container } = render(<App />);
    expect(screen.getByText("SERVER DATA UNAVAILABLE")).toBeTruthy();
    expect(screen.queryByText("Demo / Mock Data")).toBeNull();
    expect(screen.queryByText("Online")).toBeNull();
    expect(await audit(container)).toEqual([]);
  });

  it("marks the current page in the navigation", () => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "History" }));
    expect(screen.getByRole("button", { name: "History" }).getAttribute("aria-current")).toBe("page");
  });

  it("toggles between light and dark themes cleanly with no WCAG violations", async () => {
    vi.stubEnv("VITE_DEMO_MODE", "true");
    const { container } = render(<App />);
    const toggle = screen.getByRole("button", { name: /switch to dark theme/i });
    fireEvent.click(toggle);
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(await audit(container)).toEqual([]);
    fireEvent.click(screen.getByRole("button", { name: /switch to light theme/i }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });

  const CONDITIONS: Condition[] = ["connecting", "backend_down", "offline", "no_data", "sensor_fault", "stale", "current"];
  it.each(CONDITIONS)("banner for %s has no violations and exposes text, not colour alone", async condition => {
    const { container } = render(<Banner state="CRITICAL" condition={condition} level={12.4} lastValidTs="2026-10-22T10:00:00Z" validAgeSec={20} apiNote="Status request timed out." />);
    expect(await audit(container)).toEqual([]);
    const role = container.querySelector("[role]")?.getAttribute("role");
    expect(role).toBe(condition === "current" ? "alert" : "status");
    expect(container.querySelector("b")?.textContent?.length).toBeGreaterThan(3);
  });

  it("detects a deliberately broken fragment, so a clean result is meaningful", async () => {
    const { container } = render(<img src="x.png" />);
    expect((await audit(container)).some(v => v.startsWith("image-alt"))).toBe(true);
  });
});
