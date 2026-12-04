"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorActions } from "@/components/async/ErrorActions";
import { useNotificationStream } from "@/components/notifications/useNotificationStream";
import { ApiError, authedFetch } from "@/lib/authed-fetch";
import { buildMilestone2OpsSnapshot } from "@/lib/milestone2-metrics";

function kpiLabel(kpi: string): string {
  if (kpi === "denial_rate") {
    return "billing denial rate";
  }
  if (kpi === "no_show_rate") {
    return "no-show rate";
  }
  return "location metric";
}

export function OpsLiveAlerts() {
  const live = useNotificationStream();
  const [scanState, setScanState] = useState<"loading" | "done" | "error">("loading");
  const [scanError, setScanError] = useState<string | null>(null);

  const scan = useCallback(async () => {
    setScanState("loading");
    setScanError(null);
    const snapshot = buildMilestone2OpsSnapshot();
    try {
      await authedFetch("/rfp/notifications/kpi-scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          denial_rate_by_location: snapshot.denialRateByLocation,
          no_show_rate_by_location: snapshot.noShowRateByLocation,
        }),
      });
      setScanState("done");
    } catch (caught) {
      setScanState("error");
      setScanError(
        caught instanceof ApiError
          ? "Location threshold checks are unavailable. Try again."
          : "Location threshold checks are unavailable. Try again.",
      );
    }
  }, []);

  useEffect(() => {
    void scan();
  }, [scan]);

  return (
    <section className="section-card" aria-live="polite">
      <h2>Live threshold alerts</h2>
      {live.status === "connecting" || scanState === "loading" ? <p className="muted-text">Checking location rates…</p> : null}
      {live.status === "live" && scanState === "done" ? (
        <p className="muted-text">Sandra and the department heads are notified here when a location rate crosses the executive limit.</p>
      ) : null}
      {live.status === "reconnecting" ? <p className="muted-text">Reconnecting to live alerts…</p> : null}
      {scanState === "error" ? (
        <div role="alert">
          <p>{scanError}</p>
          <ErrorActions onRetry={() => void scan()} />
        </div>
      ) : null}
      {live.status === "error" ? (
        <div role="alert">
          <p>{live.error ?? "Live alerts are unavailable."}</p>
          <ErrorActions onRetry={live.retry} />
        </div>
      ) : null}
      {live.alerts.map((alert) => (
        <p className="rfp-kpi-alert" key={alert.id}>
          {alert.location_id}: {kpiLabel(alert.kpi)} is {alert.value}% (limit {alert.threshold}%).
        </p>
      ))}
    </section>
  );
}
