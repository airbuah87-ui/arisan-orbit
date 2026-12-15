"""CLI: python3 -m arisan_orbit <demo|plan|split|policy|live|serve>"""
from __future__ import annotations

import argparse
import json
from datetime import date

from .core import Group, Ledger, Member, split_payout, stroops_to_xlm, xlm_to_stroops
from .policy import AgentPolicy, PaymentIntent

DEMO_MEMBERS = [
    Member("mus", "Mus"), Member("alex", "Alex"), Member("sari", "Sari"),
    Member("budi", "Budi"), Member("rina", "Rina"),
]


def demo_group() -> Group:
    return Group("Arisan Orbit Demo", "20", DEMO_MEMBERS,
                 start=date(2026, 12, 20), cadence_days=7, seed="full-orbit-2026")


def cmd_demo(_args) -> int:
    group = demo_group()
    print(f"== {group.name}: {len(group.members)} members x "
          f"{group.contribution_xlm} XLM = pot {stroops_to_xlm(group.pot_stroops)} XLM/round")
    print("Verifiable draw (seed 'full-orbit-2026'):")
    for r in group.schedule():
        print(f"  Round {r['round']}  {r['due_date']}  -> {r['recipient_name']:<6}"
              f" pot {r['pot_xlm']} XLM  memo {r['memo']}")
    ledger = Ledger(group)
    for m in group.members[:-1]:
        ledger.record(1, m.member_id, "20")
    status = ledger.round_status(1)
    print(f"Round 1 ledger after 4/5 paid: collected "
          f"{stroops_to_xlm(status['collected_stroops'])} XLM, "
          f"shortfalls={ {k: stroops_to_xlm(v) for k, v in status['shortfalls_stroops'].items()} }")
    parts = split_payout(xlm_to_stroops("100"),
                         [("creator", 7000), ("editor", 2000), ("community-pot", 1000)])
    print("Creator split of 100 XLM:", {p["label"]: p["xlm"] for p in parts})
    policy = AgentPolicy()
    dest = "G" + "A" * 55
    for amt in ("5", "15", "50"):
        verdict = policy.evaluate(PaymentIntent(dest, amt, memo="AO1:r1:demo"))
        print(f"Agent policy {amt} XLM -> {verdict['decision']} ({'; '.join(verdict['reasons'])})")
    print("\nDry-run only. Live testnet proof: python3 -m arisan_orbit live")
    return 0


def cmd_plan(args) -> int:
    with open(args.file, encoding="utf-8") as fh:
        spec = json.load(fh)
    group = Group(
        name=spec["name"], contribution_xlm=str(spec["contribution_xlm"]),
        members=[Member(m["id"], m["name"], m.get("address", "")) for m in spec["members"]],
        start=date.fromisoformat(spec.get("start", date.today().isoformat())),
        cadence_days=int(spec.get("cadence_days", 7)), seed=spec.get("seed", "arisan-orbit"),
    )
    print(json.dumps(group.schedule(), indent=2))
    return 0


def cmd_split(args) -> int:
    splits = []
    for chunk in args.splits.split(","):
        label, bps = chunk.rsplit(":", 1)
        splits.append((label.strip(), int(bps)))
    print(json.dumps(split_payout(xlm_to_stroops(args.amount), splits), indent=2))
    return 0


def cmd_live(_args) -> int:
    from .stellar_testnet import live_demo_payment
    group = demo_group()
    first = group.schedule()[0]
    result = live_demo_payment(amount_xlm=first["pot_xlm"], memo=first["memo"])
    print(json.dumps(result, indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="arisan_orbit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo").set_defaults(fn=cmd_demo)
    p = sub.add_parser("plan"); p.add_argument("--file", required=True); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("split"); p.add_argument("--amount", required=True)
    p.add_argument("--splits", required=True, help="label:bps,label:bps (bps sum 10000)")
    p.set_defaults(fn=cmd_split)
    sub.add_parser("live", help="REAL testnet tx via friendbot (throwaway keys)").set_defaults(fn=cmd_live)
    p = sub.add_parser("serve"); p.add_argument("--port", type=int, default=8765)
    p.set_defaults(fn=lambda a: __import__("arisan_orbit.web", fromlist=["serve"]).serve(a.port) or 0)
    args = parser.parse_args(argv)
    return args.fn(args)
