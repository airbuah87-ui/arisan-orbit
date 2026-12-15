# ArisanOrbit — pitch (paste-ready for DoraHacks)

**One line:** The arisan notebook, rebuilt on Stellar — verifiable draw,
auditable memo-tagged payments, and AI-agent guardrails with hard caps.

**Problem.** Arisan (rotating savings) is Indonesia's oldest fintech:
millions of circles, run on trust, chat screenshots and a notebook. Two
things break circles: disputes over who gets paid first, and an organiser
who "forgets" a contribution. Creator teams have the mirror problem —
sponsor money arrives, then a manual, argument-prone split.

**Solution.** ArisanOrbit computes the whole circle up front. The payout
order is a deterministic draw (`sha256(seed:member_id)`) anyone can verify
from the published seed. Each round's pot is paid as a Stellar payment
whose memo binds it to that round (`AO1:r1:…`), so the audit trail is the
chain itself. The same integer-stroop engine splits creator payouts by
basis points with zero rounding loss. And because 2026 Stellar shipped
agent payments, an AI assistant can prepare these payments only inside a
policy the human set: per-transaction cap, daily cap, allowlist, and a
human-approval threshold. The agent proposes; the policy disposes.

**Proof it runs.** 16 unit tests, a zero-dependency dashboard, and a live
testnet pot payout (100 XLM, memo-tagged) — tx hash in DEMO_TX.md,
reproducible in one command with friendbot throwaway accounts.

**Market.** Indonesia-first: family/office/online arisan, creator teams,
and remittance-funded family circles (stablecoin pot on the roadmap).
WhatsApp-bot front-end next, because that is where arisan already lives.

**Honest scope.** Prototype settles as Stellar payments with an off-chain
contribution ledger; Soroban escrow is the next milestone, not claimed here.
