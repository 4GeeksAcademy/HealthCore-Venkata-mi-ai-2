import type { Metadata } from "next";
import Link from "next/link";
import { Milestone2OpsPanel } from "@/components/ops/Milestone2OpsPanel";
import { OpsLiveAlerts } from "@/components/ops/OpsLiveAlerts";

export const metadata: Metadata = {
  title: "Operations",
};

export default function OpsPage() {
  return (
    <main className="app-shell">
      <div className="page-frame">
        <section className="page-header">
          <p className="eyebrow">HealthCore Digital · Operations</p>
          <h1>Operations</h1>
          <p>
            This screen integrates HealthCore operations TypeScript utilities from{" "}
            <code>src/utils</code> and renders their results for Monday morning
            review.
          </p>
          <div className="inline-actions">
            <Link className="link-button secondary" href="/" prefetch={false}>
              Back to welcome
            </Link>
          </div>
        </section>

        <OpsLiveAlerts />
        <Milestone2OpsPanel />
      </div>
    </main>
  );
}
