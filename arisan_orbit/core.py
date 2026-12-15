"""ArisanOrbit core: rotating-savings (arisan) schedules + payout splits.

All money math is integer stroops (1 XLM = 10_000_000 stroops). No floats
ever touch an amount, so a pot always sums exactly and a split never
creates or destroys a stroop.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

STROOPS_PER_XLM = 10_000_000
_ADDRESS_RE = re.compile(r"^G[A-Z2-7]{55}$")


def xlm_to_stroops(amount: str) -> int:
    """Parse a decimal XLM string into exact stroops. Rejects >7 dp."""
    try:
        value = Decimal(str(amount))
    except InvalidOperation as exc:
        raise ValueError(f"invalid XLM amount: {amount!r}") from exc
    if value < 0:
        raise ValueError("amount must not be negative")
    stroops = value * STROOPS_PER_XLM
    if stroops != stroops.to_integral_value():
        raise ValueError("amount has more than 7 decimal places (below 1 stroop)")
    return int(stroops)


def stroops_to_xlm(stroops: int) -> str:
    sign = "-" if stroops < 0 else ""
    whole, frac = divmod(abs(stroops), STROOPS_PER_XLM)
    return f"{sign}{whole}.{frac:07d}".rstrip("0").rstrip(".") or "0"


def is_valid_address(address: str) -> bool:
    return bool(_ADDRESS_RE.match(address or ""))


@dataclass(frozen=True)
class Member:
    member_id: str
    name: str
    address: str = ""  # optional Stellar G-address; validated when present

    def __post_init__(self) -> None:
        if not self.member_id or not self.name:
            raise ValueError("member needs an id and a name")
        if self.address and not is_valid_address(self.address):
            raise ValueError(f"invalid Stellar address for {self.member_id}")


@dataclass
class Group:
    """One arisan circle: every member contributes each round, one member
    receives the whole pot per round, everyone receives exactly once."""

    name: str
    contribution_xlm: str
    members: list[Member]
    start: date = field(default_factory=date.today)
    cadence_days: int = 7
    seed: str = "arisan-orbit"

    def __post_init__(self) -> None:
        if len(self.members) < 2:
            raise ValueError("an arisan needs at least 2 members")
        ids = [m.member_id for m in self.members]
        if len(set(ids)) != len(ids):
            raise ValueError("member ids must be unique")
        if self.cadence_days < 1:
            raise ValueError("cadence_days must be >= 1")
        if xlm_to_stroops(self.contribution_xlm) == 0:
            raise ValueError("contribution must be > 0")

    @property
    def contribution_stroops(self) -> int:
        return xlm_to_stroops(self.contribution_xlm)

    @property
    def pot_stroops(self) -> int:
        return self.contribution_stroops * len(self.members)

    def rotation_order(self) -> list[Member]:
        """Deterministic, publicly verifiable draw.

        Order = members sorted by sha256(f"{seed}:{member_id}"). Anyone with
        the seed (published before round 1) can recompute the draw, so the
        organiser cannot quietly reshuffle who gets paid first.
        """
        return sorted(
            self.members,
            key=lambda m: hashlib.sha256(f"{self.seed}:{m.member_id}".encode()).hexdigest(),
        )

    def schedule(self) -> list[dict]:
        order = self.rotation_order()
        rounds = []
        for i, recipient in enumerate(order):
            due = self.start + timedelta(days=self.cadence_days * i)
            rounds.append(
                {
                    "round": i + 1,
                    "due_date": due.isoformat(),
                    "recipient_id": recipient.member_id,
                    "recipient_name": recipient.name,
                    "recipient_address": recipient.address,
                    "contributors": [m.member_id for m in self.members],
                    "contribution_stroops": self.contribution_stroops,
                    "pot_stroops": self.pot_stroops,
                    "pot_xlm": stroops_to_xlm(self.pot_stroops),
                    "memo": round_memo(self.name, i + 1, recipient.member_id),
                }
            )
        return rounds


def round_memo(group_name: str, round_no: int, recipient_id: str) -> str:
    """Stellar text memo (<= 28 bytes) binding a payment to a round."""
    digest = hashlib.sha256(f"{group_name}:{round_no}:{recipient_id}".encode()).hexdigest()[:8]
    memo = f"AO1:r{round_no}:{digest}"
    assert len(memo.encode()) <= 28
    return memo


def split_payout(total_stroops: int, splits: list[tuple[str, int]]) -> list[dict]:
    """Split stroops by basis points using largest-remainder rounding.

    splits = [(label, bps), ...] with bps summing to exactly 10_000.
    Guarantees sum(parts) == total_stroops, dust included.
    """
    if total_stroops < 0:
        raise ValueError("total must not be negative")
    if not splits:
        raise ValueError("at least one split is required")
    if sum(bps for _, bps in splits) != 10_000:
        raise ValueError("split basis points must sum to 10000")
    if any(bps < 0 for _, bps in splits):
        raise ValueError("split basis points must not be negative")

    raw = [(label, total_stroops * bps, bps) for label, bps in splits]
    parts = [{"label": label, "bps": bps, "stroops": num // 10_000, "_rem": num % 10_000}
             for label, num, bps in raw]
    dust = total_stroops - sum(p["stroops"] for p in parts)
    for part in sorted(parts, key=lambda p: -p["_rem"])[:dust]:
        part["stroops"] += 1
    for part in parts:
        part["xlm"] = stroops_to_xlm(part["stroops"])
        del part["_rem"]
    assert sum(p["stroops"] for p in parts) == total_stroops
    return parts


class Ledger:
    """Contribution ledger for one group: who paid, who is short, pot state."""

    def __init__(self, group: Group):
        self.group = group
        self._paid: dict[tuple[int, str], int] = {}

    def record(self, round_no: int, member_id: str, amount_xlm: str) -> None:
        if member_id not in {m.member_id for m in self.group.members}:
            raise ValueError(f"unknown member {member_id}")
        if not 1 <= round_no <= len(self.group.members):
            raise ValueError(f"round must be 1..{len(self.group.members)}")
        key = (round_no, member_id)
        self._paid[key] = self._paid.get(key, 0) + xlm_to_stroops(amount_xlm)

    def round_status(self, round_no: int) -> dict:
        due = self.group.contribution_stroops
        paid = {m.member_id: self._paid.get((round_no, m.member_id), 0)
                for m in self.group.members}
        short = {mid: due - amt for mid, amt in paid.items() if amt < due}
        collected = sum(paid.values())
        return {
            "round": round_no,
            "collected_stroops": collected,
            "pot_stroops": self.group.pot_stroops,
            "complete": not short,
            "shortfalls_stroops": short,
            "ready_to_pay": collected >= self.group.pot_stroops,
        }


def canonical_hash(payload: dict) -> str:
    """Stable sha256 of a JSON payload (for memos / audit anchors)."""
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()
