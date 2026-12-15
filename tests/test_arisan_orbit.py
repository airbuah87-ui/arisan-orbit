import unittest
from datetime import date

from arisan_orbit.core import (Group, Ledger, Member, is_valid_address,
                               round_memo, split_payout, stroops_to_xlm,
                               xlm_to_stroops)
from arisan_orbit.policy import ALLOW, DENY, NEEDS_APPROVAL, AgentPolicy, PaymentIntent
from arisan_orbit.web import demo_payload

VALID = "G" + "A" * 55


def make_group(n=5, contribution="20", seed="full-orbit-2026"):
    return Group("Demo", contribution,
                 [Member(f"m{i}", f"Member{i}") for i in range(n)],
                 start=date(2026, 12, 20), seed=seed)


class TestMoney(unittest.TestCase):
    def test_stroop_conversion_exact(self):
        self.assertEqual(xlm_to_stroops("1"), 10_000_000)
        self.assertEqual(xlm_to_stroops("0.0000001"), 1)
        self.assertEqual(xlm_to_stroops("12.5"), 125_000_000)
        self.assertEqual(stroops_to_xlm(125_000_000), "12.5")
        self.assertEqual(stroops_to_xlm(1), "0.0000001")
        self.assertEqual(stroops_to_xlm(0), "0")

    def test_rejects_sub_stroop_and_negative(self):
        with self.assertRaises(ValueError):
            xlm_to_stroops("0.00000001")
        with self.assertRaises(ValueError):
            xlm_to_stroops("-1")
        with self.assertRaises(ValueError):
            xlm_to_stroops("not-money")


class TestGroup(unittest.TestCase):
    def test_pot_and_schedule(self):
        g = make_group()
        self.assertEqual(g.pot_stroops, xlm_to_stroops("100"))
        sched = g.schedule()
        self.assertEqual(len(sched), 5)
        self.assertEqual({r["recipient_id"] for r in sched},
                         {m.member_id for m in g.members})  # everyone paid once
        self.assertEqual(sched[1]["due_date"], "2026-12-27")  # weekly cadence

    def test_draw_is_deterministic_and_seed_sensitive(self):
        a = [m.member_id for m in make_group(seed="s1").rotation_order()]
        b = [m.member_id for m in make_group(seed="s1").rotation_order()]
        c = [m.member_id for m in make_group(seed="s2").rotation_order()]
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_validation(self):
        with self.assertRaises(ValueError):
            make_group(n=1)
        with self.assertRaises(ValueError):
            Group("X", "0", [Member("a", "A"), Member("b", "B")])
        with self.assertRaises(ValueError):
            Member("a", "A", address="not-an-address")
        self.assertTrue(is_valid_address(VALID))
        self.assertFalse(is_valid_address("S" + "A" * 55))  # secret key shape rejected

    def test_memo_fits_stellar_limit(self):
        memo = round_memo("A very long group name here", 12, "someone")
        self.assertLessEqual(len(memo.encode()), 28)
        self.assertTrue(memo.startswith("AO1:r12:"))


class TestSplit(unittest.TestCase):
    def test_exact_split(self):
        parts = split_payout(xlm_to_stroops("100"),
                             [("creator", 7000), ("editor", 2000), ("pot", 1000)])
        self.assertEqual([p["xlm"] for p in parts], ["70", "20", "10"])

    def test_dust_never_created_or_destroyed(self):
        for total in (1, 2, 3, 7, 100, 999_999):
            parts = split_payout(total, [("a", 3333), ("b", 3333), ("c", 3334)])
            self.assertEqual(sum(p["stroops"] for p in parts), total)

    def test_bps_must_sum_10000(self):
        with self.assertRaises(ValueError):
            split_payout(100, [("a", 5000), ("b", 4000)])


class TestLedger(unittest.TestCase):
    def test_shortfall_and_completion(self):
        g = make_group()
        ledger = Ledger(g)
        for m in g.members[:-1]:
            ledger.record(1, m.member_id, "20")
        st = ledger.round_status(1)
        self.assertFalse(st["complete"])
        self.assertEqual(st["shortfalls_stroops"], {g.members[-1].member_id: xlm_to_stroops("20")})
        ledger.record(1, g.members[-1].member_id, "20")
        st = ledger.round_status(1)
        self.assertTrue(st["complete"] and st["ready_to_pay"])

    def test_partial_payments_accumulate(self):
        g = make_group(n=2)
        ledger = Ledger(g)
        ledger.record(1, "m0", "7.5")
        ledger.record(1, "m0", "12.5")
        self.assertNotIn("m0", ledger.round_status(1)["shortfalls_stroops"])

    def test_unknown_member_and_round_rejected(self):
        ledger = Ledger(make_group())
        with self.assertRaises(ValueError):
            ledger.record(1, "ghost", "20")
        with self.assertRaises(ValueError):
            ledger.record(99, "m0", "20")


class TestPolicy(unittest.TestCase):
    def test_allow_approve_deny_ladder(self):
        p = AgentPolicy()  # cap 25/tx, approval >10, daily 100
        self.assertEqual(p.evaluate(PaymentIntent(VALID, "5"))["decision"], ALLOW)
        self.assertEqual(p.evaluate(PaymentIntent(VALID, "15"))["decision"], NEEDS_APPROVAL)
        self.assertEqual(p.evaluate(PaymentIntent(VALID, "50"))["decision"], DENY)

    def test_allowlist_and_bad_address(self):
        p = AgentPolicy(allowlist={VALID})
        self.assertEqual(p.evaluate(PaymentIntent("G" + "B" * 55, "1"))["decision"], DENY)
        self.assertEqual(p.evaluate(PaymentIntent("garbage", "1"))["decision"], DENY)

    def test_daily_cap_counts_recorded_spend(self):
        p = AgentPolicy(max_per_tx_xlm="100", approval_threshold_xlm="1000",
                        daily_cap_xlm="30")
        p.record_spend(PaymentIntent(VALID, "25"), today=date(2026, 12, 20))
        verdict = p.evaluate(PaymentIntent(VALID, "10"), today=date(2026, 12, 20))
        self.assertEqual(verdict["decision"], DENY)
        verdict = p.evaluate(PaymentIntent(VALID, "10"), today=date(2026, 12, 21))
        self.assertEqual(verdict["decision"], ALLOW)


class TestWebPayload(unittest.TestCase):
    def test_demo_payload_shape(self):
        payload = demo_payload()
        self.assertEqual(len(payload["schedule"]), 5)
        self.assertEqual(sum(p["stroops"] for p in payload["creator_split_100_xlm"]),
                         xlm_to_stroops("100"))


if __name__ == "__main__":
    unittest.main()
