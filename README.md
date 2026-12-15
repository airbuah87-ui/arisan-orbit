# ArisanOrbit — transparent arisan + creator splits on Stellar

**Stellar Hacks: Full Orbit submission.** Arisan (rotating savings circles)
moves billions of rupiah across Indonesia every month on trust and a
notebook. ArisanOrbit puts the circle on Stellar: a publicly verifiable
draw decides who receives each round's pot, every contribution and payout
is a memo-tagged Stellar payment anyone can audit, and an agent-policy
layer lets an AI assistant prepare payments without ever being able to
exceed caps the human set.

It also ships the same exact-money engine as a **creator payout splitter**
(e.g. 70% creator / 20% editor / 10% community pot) — the split a small
creator team actually needs when a sponsor pays in XLM/stablecoins.

## What runs today (honest scope)

- ✅ Arisan engine: groups, weekly/custom cadence, pot math, schedule
- ✅ Verifiable draw: order = sort by `sha256(seed:member_id)` — publish the
  seed before round 1 and nobody can reshuffle the payout order
- ✅ Contribution ledger with per-member shortfall tracking
- ✅ Payout splitter with largest-remainder rounding — splits always sum
  exactly, down to the last stroop (1 XLM = 10,000,000 stroops, integer
  math only, no floats)
- ✅ Agent guardrails: per-tx cap, daily cap, destination allowlist,
  human-approval threshold → `ALLOW / NEEDS_APPROVAL / DENY`
- ✅ Live Stellar **testnet** payment via friendbot + Horizon, memo-bound
  to the arisan round (see `DEMO_TX.md` for the tx hash)
- ✅ Zero-dependency web dashboard + JSON API
- 🚧 Not yet: Soroban escrow contract (roadmap), mainnet, mobile wallet UI.
  Contributions are tracked in the ledger and settled as Stellar payments;
  funds are not custodied by this prototype.

## Run it (60 seconds, no dependencies for the core)

```bash
python3 -m arisan_orbit demo                 # schedule, ledger, split, policy
python3 -m unittest discover -s tests -v     # 16 tests
python3 -m arisan_orbit serve --port 8765    # dashboard http://127.0.0.1:8765
python3 -m arisan_orbit plan --file examples/group.json
python3 -m arisan_orbit split --amount 100 --splits creator:7000,editor:2000,pot:1000
```

## Live testnet proof

```bash
pip install -r requirements.txt   # stellar-sdk, only needed for this step
python3 -m arisan_orbit live      # friendbot-funds throwaway accounts, pays the round-1 pot
```

Safety fence, enforced in code: **testnet only** (passphrase asserted, no
mainnet code path), throwaway keypairs generated in memory and never
printed or stored, dry-run by default. Only public keys + tx hash are output.

Latest verified testnet transaction: see [DEMO_TX.md](DEMO_TX.md).

## Who it's for

- Arisan organisers (family, office, neighbourhood, online communities)
  who are tired of "trust me" bookkeeping and payout-order disputes.
- Indonesian creator teams splitting sponsor/affiliate income.
- Anyone letting an AI agent touch payments who wants hard caps first.

## Roadmap

1. Soroban escrow: contributions locked per round, auto-release to the
   drawn recipient, missed-contribution rules enforced by contract.
2. Stablecoin pots (USDC on Stellar) for remittance-funded family arisan.
3. WhatsApp/Telegram bot front-end — where arisan already lives.
4. SEP-24 anchor cash-in/out for rupiah on/off-ramp.

## Layout

```
arisan_orbit/core.py            money math, groups, draw, ledger, splits
arisan_orbit/policy.py          agent-payment guardrails
arisan_orbit/stellar_testnet.py friendbot + Horizon payment (testnet only)
arisan_orbit/cli.py  web.py     CLI + zero-dependency dashboard
tests/                          16 unit tests (stdlib unittest)
examples/group.json             sample arisan group
```

MIT licensed. Built during Stellar Hacks: Full Orbit (Dec 2026).
