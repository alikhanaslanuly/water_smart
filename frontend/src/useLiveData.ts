import { useCallback, useEffect, useRef, useState } from "react";
import { fetchLiveDevices, fetchLiveEvents, fetchLiveMeasurements, fetchLiveStatus } from "./services/api";
import type { DeviceItem, DrainEvent, Measurement, StatusResponse } from "./types/telemetry";

const STATUS_INTERVAL_MS = 2000;
const DETAIL_INTERVAL_MS = 10000;

const messageOf = (e: unknown) => (e instanceof Error ? e.message : "Backend unreachable");

export interface LiveData {
  devices: DeviceItem[];
  status: StatusResponse | null;
  fetchedAt: number | null;
  statusError: string | null;
  measurements: Measurement[];
  historyError: string | null;
  events: DrainEvent[];
  eventsError: string | null;
  refresh: () => Promise<void>;
}

export function useLiveData(enabled: boolean, activeDevice: string): LiveData {
  const [devices, setDevices] = useState<DeviceItem[]>([{ id: activeDevice, name: activeDevice }]);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [fetchedAt, setFetchedAt] = useState<number | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [measurements, setMeasurements] = useState<Measurement[]>([]);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [events, setEvents] = useState<DrainEvent[]>([]);
  const [eventsError, setEventsError] = useState<string | null>(null);
  const mounted = useRef(true);
  const limits = useRef({ warn: 15, crit: 20 });

  const pollDevices = useCallback(async () => {
    try {
      const next = await fetchLiveDevices();
      if (!mounted.current || !next.length) return;
      setDevices(next);
    } catch {
      void 0;
    }
  }, []);

  const pollStatus = useCallback(async () => {
    try {
      const next = await fetchLiveStatus(activeDevice);
      if (!mounted.current) return;
      limits.current = { warn: next.thresholds.warning_cm, crit: next.thresholds.critical_cm };
      setStatus(next);
      setFetchedAt(Date.now());
      setStatusError(null);
    } catch (e) {
      if (mounted.current) setStatusError(messageOf(e));
    }
  }, [activeDevice]);

  const pollHistory = useCallback(async () => {
    try {
      const next = await fetchLiveMeasurements(limits.current.warn, limits.current.crit, activeDevice);
      if (!mounted.current) return;
      setMeasurements(next);
      setHistoryError(null);
    } catch (e) {
      if (mounted.current) setHistoryError(messageOf(e));
    }
  }, [activeDevice]);

  const pollEvents = useCallback(async () => {
    try {
      const next = await fetchLiveEvents(activeDevice);
      if (!mounted.current) return;
      setEvents(next);
      setEventsError(null);
    } catch (e) {
      if (mounted.current) setEventsError(messageOf(e));
    }
  }, [activeDevice]);

  const refresh = useCallback(async () => {
    await pollStatus();
    await Promise.all([pollHistory(), pollEvents()]);
  }, [pollStatus, pollHistory, pollEvents]);

  useEffect(() => {
    if (!enabled) return;
    mounted.current = true;
    setStatus(null);
    setFetchedAt(null);
    setStatusError(null);
    setMeasurements([]);
    setEvents([]);
    pollDevices();
    refresh();
    const fast = setInterval(pollStatus, STATUS_INTERVAL_MS);
    const slow = setInterval(() => { pollHistory(); pollEvents(); }, DETAIL_INTERVAL_MS);
    return () => { mounted.current = false; clearInterval(fast); clearInterval(slow); };
  }, [enabled, activeDevice, refresh, pollDevices, pollStatus, pollHistory, pollEvents]);

  return { devices, status, fetchedAt, statusError, measurements, historyError, events, eventsError, refresh };
}
