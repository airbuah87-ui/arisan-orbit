# Demo script (2 minutes, screen-record friendly)

1. `python3 -m arisan_orbit demo` — "5 members, 20 XLM each, 100 XLM pot.
   The draw is verifiable from the seed; round 1 pays Mus, memo AO1:r1:…"
   Point at ledger shortfall (Rina still owes 20) and the 70/20/10 split.
2. Policy ladder in the same output: 5 XLM ALLOW, 15 NEEDS_APPROVAL,
   50 DENY — "the agent can prepare payments, never exceed my caps."
3. `python3 -m arisan_orbit serve` → open http://127.0.0.1:8765 —
   dashboard schedule + split. Show `/api/demo` JSON briefly.
4. `python3 -m arisan_orbit live` — friendbot funds throwaway testnet
   accounts and pays the 100 XLM pot with the round memo. Open the
   stellar.expert testnet explorer link from the output / DEMO_TX.md.
5. Close: "Notebook arisan → auditable Stellar circle. Next: Soroban
   escrow + WhatsApp bot."
