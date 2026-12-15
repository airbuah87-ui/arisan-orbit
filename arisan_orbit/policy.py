"""Agent-payment guardrails.

2026 Stellar shipped agent payments; the missing piece for ordinary users
is a policy layer an AI agent cannot talk its way past. An agent proposes a
PaymentIntent; this module returns ALLOW / NEEDS_APPROVAL / DENY with
reasons. The signer only ever signs ALLOW (or human-approved) intents.
Dry-run is the default everywhere in this repo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .core import is_valid_address, xlm_to_stroops

ALLOW, NEEDS_APPROVAL, DENY = "ALLOW", "NEEDS_APPROVAL", "DENY"


@dataclass(frozen=True)
class PaymentIntent:
    destination: str
    amount_xlm: str
    memo: str = ""
    purpose: str = ""

    @property
    def amount_stroops(self) -> int:
        return xlm_to_stroops(self.amount_xlm)


@dataclass
class AgentPolicy:
    max_per_tx_xlm: str = "25"
    daily_cap_xlm: str = "100"
    approval_threshold_xlm: str = "10"
    allowlist: set[str] = field(default_factory=set)  # empty = any valid address
    _spent_today: dict[date, int] = field(default_factory=dict)

    def evaluate(self, intent: PaymentIntent, today: date | None = None) -> dict:
        today = today or date.today()
        reasons: list[str] = []
        try:
            amount = intent.amount_stroops
        except ValueError as exc:
            return {"decision": DENY, "reasons": [str(exc)]}
        if amount == 0:
            reasons.append("zero amount")
        if not is_valid_address(intent.destination):
            reasons.append("destination is not a valid Stellar G-address")
        if self.allowlist and intent.destination not in self.allowlist:
            reasons.append("destination not on allowlist")
        if amount > xlm_to_stroops(self.max_per_tx_xlm):
            reasons.append(f"exceeds per-transaction cap {self.max_per_tx_xlm} XLM")
        spent = self._spent_today.get(today, 0)
        if spent + amount > xlm_to_stroops(self.daily_cap_xlm):
            reasons.append(f"exceeds daily cap {self.daily_cap_xlm} XLM")
        if len(intent.memo.encode()) > 28:
            reasons.append("memo exceeds Stellar 28-byte text limit")
        if reasons:
            return {"decision": DENY, "reasons": reasons}
        if amount > xlm_to_stroops(self.approval_threshold_xlm):
            return {
                "decision": NEEDS_APPROVAL,
                "reasons": [f"above human-approval threshold {self.approval_threshold_xlm} XLM"],
            }
        return {"decision": ALLOW, "reasons": ["within policy"]}

    def record_spend(self, intent: PaymentIntent, today: date | None = None) -> None:
        """Call only after a transaction actually succeeds on-chain."""
        today = today or date.today()
        self._spent_today[today] = self._spent_today.get(today, 0) + intent.amount_stroops
