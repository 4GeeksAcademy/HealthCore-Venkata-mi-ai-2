# BRIEFING — HealthCore

## Secure Practices for AI Integration in Systems

Source: [healthcore-BRIEFING.md](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/contexts/cybersecurity-analysis/healthcore-BRIEFING.md) in the 4Geeks syllabus. Copied here so the OWASP audit sits next to the challenge. No patient identifiers are added in this copy.

---

## 1. Why this matters to HealthCore

HealthCore Digital runs clinical and operational systems across 9 US clinics (Texas, Florida, Georgia) and 3 UK clinics (London and Manchester). Any AI component that processes patient data is subject to HIPAA (US) and UK GDPR (UK) at the same time.

No event, table, endpoint response, log, or AI output may contain PHI, patient identifiers, or sensitive health data. Audit that an action occurred, not the clinical content.

## 2. Regulatory framework

- United States: HIPAA. Breach notice may take up to 60 days. Claims or clinical pipelines need a Business Associate Agreement with each vendor, including the language-model provider.
- United Kingdom: UK GDPR. Notice to the ICO is required within 72 hours of detecting a breach. A Data Processing Agreement is required with each external processor.

These are separate regimes. Deadlines, the authority to notify, and patient access rights differ.

## 3. AI systems inventory

| Component | What it does | Main risk |
| --- | --- | --- |
| Clinical documentation assistant | Draft note from a visit | Leakage if the draft leaves physician review, or if logs keep clinical text |
| Automated referral workflow | Route a referral and notify the patient | Acting without a person confirming the send |
| RAG over clinical protocols | Staff questions on policies | Instructions hidden in a retrieved document |
| Compliance agent | What is allowed under HIPAA and UK GDPR | Inventing a rule |
| Access audit log | Who accessed which record, and when | The log must not store the clinical content |

## 4. Irreversible actions

These need a person to confirm them: signing or sending an AI clinical note, notifying a patient about a result or a treatment change, sharing history between clinics outside the referral workflow, and changing a referral or appointment status with no audit record.

## 5. OWASP scope for this ticket

Include the systems in section 3, the clinical KPI dashboard when it uses server-sent events, and the staff frontend. Evidence uses synthetic IDs only.

Server baseline: SSH model, non-root deploy user, firewall. Clinical APIs and dashboards are reached over HTTPS. Database, queue, and model-admin ports are not public.

Agent checks to prioritize: broken access control on tools, storage of model and integration secrets, and debug or auto-send misconfiguration.
