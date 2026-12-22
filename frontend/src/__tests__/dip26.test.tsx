import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import Dashboard from "../pages/Dashboard";
import SettingsPage from "../pages/ThresholdSettings";
import { Banner } from "../components/StatusBadge";
import type { Ctx } from "../types/telemetry";

beforeAll(() => {
  class RO { observe() {} unobserve() {} disconnect() {} }
  (globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO;
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  cleanup();
  localStorage.clear();
});

function makeCtx(overrides: Partial<Ctx> = {}): Ctx {
  const now = new Date("2026-12-22T10:00:10Z");
  return {
    deviceId: "esp32-001",
    devices: [
      { id: "esp32-001", name: "Main Vessel Sensor" },
      { id: "esp32-002", name: "Backup Channel Sensor" }
    ],
    setDeviceId: vi.fn(),
    level: 16.2,
    warn: 15,
    crit: 20,
    state: "WARNING",
    condition: "current",
    isCurrent: true,
    online: true,
    sensorOk: true,
    lastTs: "2026-12-22T10:00:08Z",
    lastValidTs: "2026-12-22T10:00:05Z",
    lastSeenTs: "2026-12-22T10:00:08Z",
    validAgeSec: 5,
    delta: 0.4,
    eta: null,
    etaReason: "Trend slope below threshold",
    pump: { mode: "simulated", state: "INHIBITED", reason: "Waiting for valid trend confirmation" },
    measurements: [
      { id: 1, timestamp: "2026-12-22T10:00:00Z", level: 15.8, state: "WARNING", sensorOk: true, seq: 10 },
      { id: 2, timestamp: "2026-12-22T10:00:05Z", level: 16.2, state: "WARNING", sensorOk: true, seq: 11 }
    ],
    events: [],
    connEvents: [],
    now,
    saved: { warning: 15, critical: 20, offlineTimeout: 15, trendEnabled: false },
    setSaved: vi.fn(),
    changes: [],
    setChanges: vi.fn(),
    refresh: vi.fn(),
    isLive: true,
    thresholdsKnown: true,
    setPage: vi.fn(),
    apiNote: null,
    historyNote: null,
    eventsNote: null,
    saveLiveThresholds: vi.fn().mockResolvedValue(undefined),
    theme: "light",
    ...overrides
  };
}

describe("DIP-26 API integration UI (VT-06, VT-08)", () => {
  it("renders level, state, simulated pump state with reason, and backend forecast reason (VT-06)", () => {
    render(<Dashboard {...makeCtx()} />);
    expect(screen.getByText("WARNING")).toBeTruthy();
    expect(screen.getByText("Simulation")).toBeTruthy();
    expect(screen.getByText("INHIBITED")).toBeTruthy();
    expect(screen.getByText("Waiting for valid trend confirmation")).toBeTruthy();
    expect(screen.getByText("Trend slope below threshold")).toBeTruthy();
  });

  it("renders NO DATA text instead of UNKNOWN when backend state is NO_DATA", () => {
    render(<Banner state="NO_DATA" condition="current" level={null} lastValidTs={null} validAgeSec={null} apiNote={null} />);
    expect(screen.getByText("NO DATA")).toBeTruthy();
    expect(screen.queryByText("UNKNOWN")).toBeNull();
  });

  it("displays three distinct messages for offline, sensor fault, and server outage (VT-08)", () => {
    const a = render(<Banner state="NO_DATA" condition="offline" level={14.1} lastValidTs="2026-12-22T09:59:00Z" validAgeSec={70} apiNote={null} />);
    const offlineTitle = a.container.querySelector("b")?.textContent;
    a.unmount();

    const b = render(<Banner state="NORMAL" condition="sensor_fault" level={14.1} lastValidTs="2026-12-22T09:59:55Z" validAgeSec={15} apiNote={null} />);
    const faultTitle = b.container.querySelector("b")?.textContent;
    b.unmount();

    const c = render(<Banner state="NORMAL" condition="backend_down" level={14.1} lastValidTs="2026-12-22T09:59:55Z" validAgeSec={15} apiNote="HTTP 500" />);
    const serverTitle = c.container.querySelector("b")?.textContent;
    c.unmount();

    expect(new Set([offlineTitle, faultTitle, serverTitle]).size).toBe(3);
    expect(offlineTitle).toBe("DEVICE OFFLINE");
    expect(faultTitle).toBe("SENSOR FAULT");
    expect(serverTitle).toBe("SERVER DATA UNAVAILABLE");
  });

  it("keeps old thresholds when PUT fails and never stores admin key in localStorage", async () => {
    const saveLiveThresholds = vi.fn().mockRejectedValue(new Error("The server rejected the admin key."));
    const ctx = makeCtx({ saveLiveThresholds });
    render(<SettingsPage {...ctx} />);
    fireEvent.change(screen.getByLabelText("Warning Threshold"), { target: { value: "12" } });
    fireEvent.change(screen.getByLabelText("Critical Threshold"), { target: { value: "18" } });
    fireEvent.change(screen.getByLabelText("Admin key"), { target: { value: "secret-tab-only" } });
    fireEvent.click(screen.getByRole("button", { name: /save changes/i }));

    await waitFor(() => {
      expect(screen.getByText("The server rejected the admin key.")).toBeTruthy();
    });
    expect(ctx.setSaved).not.toHaveBeenCalled();
    expect(localStorage.length).toBe(0);
  });
});
