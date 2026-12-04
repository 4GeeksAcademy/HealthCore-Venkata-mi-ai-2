"""Human confirmation for actions the HealthCore briefing treats as irreversible.

Signing or sending a clinical note, notifying a patient, sharing history across
clinics, and changing a referral or appointment are named here even though this
repository has no sender for them. Desk memory and the RFP final document do
have writers, and those writers call this gate.
"""

from __future__ import annotations

IRREVERSIBLE_ACTIONS = frozenset(
    {
        "sign_or_send_clinical_note",
        "notify_patient",
        "share_history_across_clinics",
        "change_referral_or_appointment",
        "store_desk_memory",
        "store_rfp_final_document",
    }
)


class ConfirmationRequired(Exception):
    """A person has not confirmed this irreversible action. Nothing was written."""

    def __init__(self, action: str) -> None:
        self.action = action
        super().__init__(action)


def require_human_confirmation(action: str, confirmed: bool) -> None:
    """Allow the write only when the action is known and a person confirmed it."""
    if action not in IRREVERSIBLE_ACTIONS or not confirmed:
        raise ConfirmationRequired(action)
