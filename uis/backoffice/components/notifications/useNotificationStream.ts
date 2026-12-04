"use client";

import { useCallback, useEffect, useState } from "react";
import { getAuthToken } from "@/lib/auth-storage";
import { resolveApiUrl } from "@/lib/authed-fetch";
import {
  backoffMs,
  consumeSseBuffer,
  insertAlert,
  type ThresholdAlert,
  type TicketNotice,
} from "@/lib/sse-notifications";

export type StreamStatus = "connecting" | "live" | "reconnecting" | "error";

type Options = {
  onTicket?: (ticket: TicketNotice) => void;
  recoverTickets?: () => Promise<void>;
};

function readTicket(frameData: string): TicketNotice | null {
  try {
    const parsed = JSON.parse(frameData) as TicketNotice;
    if (!parsed?.ticket_id) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

function readAlert(frameId: string, frameData: string): ThresholdAlert | null {
  try {
    const parsed = JSON.parse(frameData) as Omit<ThresholdAlert, "id">;
    if (!parsed?.location_id || !parsed?.kpi) {
      return null;
    }
    return {
      id: frameId,
      location_id: parsed.location_id,
      kpi: parsed.kpi,
      value: Number(parsed.value),
      threshold: Number(parsed.threshold),
    };
  } catch {
    return null;
  }
}

export function useNotificationStream({ onTicket, recoverTickets }: Options = {}) {
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [error, setError] = useState<string | null>(null);
  const [notices, setNotices] = useState<TicketNotice[]>([]);
  const [alerts, setAlerts] = useState<ThresholdAlert[]>([]);
  const [retryToken, setRetryToken] = useState(0);

  const retry = useCallback(() => {
    setError(null);
    setStatus("connecting");
    setRetryToken((value) => value + 1);
  }, []);

  useEffect(() => {
    let stopped = false;
    let attempt = 0;
    let lastId = "";
    const controller = new AbortController();

    async function loop() {
      while (!stopped) {
        if (attempt > 0) {
          setStatus("reconnecting");
          await new Promise((resolve) => setTimeout(resolve, backoffMs(attempt)));
          if (stopped) {
            return;
          }
          try {
            await recoverTickets?.();
          } catch {
            setError("The ticket list could not be refreshed. Live notices will keep trying.");
          }
        } else {
          setStatus("connecting");
        }

        const token = getAuthToken();
        if (!token) {
          setStatus("error");
          setError("Sign in again to receive proposal notices.");
          return;
        }

        try {
          const headers = new Headers();
          headers.set("Authorization", `Bearer ${token}`);
          headers.set("Accept", "text/event-stream");
          if (lastId) {
            headers.set("Last-Event-ID", lastId);
          }
          const response = await fetch(resolveApiUrl("/rfp/notifications/stream"), {
            headers,
            signal: controller.signal,
          });
          if (response.status === 401) {
            setStatus("error");
            setError("Sign in again to receive proposal notices.");
            return;
          }
          if (!response.ok || !response.body) {
            throw new Error("stream");
          }
          setStatus("live");
          setError(null);
          attempt = 0;
          const reader = response.body.getReader();
          const decoder = new TextDecoder();
          let buffer = "";
          while (!stopped) {
            const step = await reader.read();
            if (step.done) {
              throw new Error("closed");
            }
            buffer += decoder.decode(step.value, { stream: true });
            const parsed = consumeSseBuffer(buffer);
            buffer = parsed.rest;
            for (const frame of parsed.events) {
              if (frame.id) {
                lastId = frame.id;
              }
              if (frame.event === "rfp_ticket_created") {
                const ticket = readTicket(frame.data);
                if (!ticket) {
                  continue;
                }
                setNotices((current) =>
                  current.some((item) => item.ticket_id === ticket.ticket_id) ? current : [ticket, ...current],
                );
                onTicket?.(ticket);
              } else if (frame.event === "kpi_threshold_alert") {
                const alert = readAlert(frame.id, frame.data);
                if (alert) {
                  setAlerts((current) => insertAlert(current, alert));
                }
              }
            }
          }
        } catch (caught) {
          if (stopped || (caught instanceof DOMException && caught.name === "AbortError")) {
            return;
          }
          attempt += 1;
          setStatus("reconnecting");
        }
      }
    }

    void loop();
    return () => {
      stopped = true;
      controller.abort();
    };
  }, [onTicket, recoverTickets, retryToken]);

  return { status, error, notices, alerts, retry };
}
