"""Stellar TESTNET integration (friendbot + Horizon payment).

Safety fence, enforced in code:
- Testnet only. The network passphrase is asserted; there is no mainnet
  code path and no environment variable can switch networks.
- Throwaway keypairs are generated in memory for the live demo, used once,
  and never printed, logged, or written to disk. Only public keys and the
  transaction hash leave this module.
- `stellar-sdk` is an optional dependency; the core app runs without it.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.error
import urllib.request

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
TESTNET_PASSPHRASE = "Test SDF Network ; September 2015"


def _sdk():
    try:
        import stellar_sdk
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "stellar-sdk not installed; run: pip install -r requirements.txt"
        ) from exc
    assert stellar_sdk.Network.TESTNET_NETWORK_PASSPHRASE == TESTNET_PASSPHRASE
    return stellar_sdk


def fund_with_friendbot(public_key: str, timeout: int = 60) -> dict:
    """Ask friendbot to create+fund a testnet account (10,000 fake XLM)."""
    url = f"{FRIENDBOT}?{urllib.parse.urlencode({'addr': public_key})}"
    req = urllib.request.Request(url, headers={"User-Agent": "ArisanOrbit/0.1 (testnet demo)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"friendbot HTTP {exc.code}: {exc.read().decode()[:200]}") from exc


def account_balances(public_key: str, timeout: int = 30) -> list[dict]:
    url = f"{HORIZON_TESTNET}/accounts/{public_key}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        data = json.loads(resp.read().decode())
    return data.get("balances", [])


def live_demo_payment(amount_xlm: str = "10", memo: str = "AO1:r1:demo") -> dict:
    """End-to-end testnet proof: two throwaway accounts, friendbot funding,
    one memo-tagged payment (the arisan pot payout). Returns public data only.
    """
    sdk = _sdk()
    if len(memo.encode()) > 28:
        raise ValueError("memo exceeds 28 bytes")
    payer = sdk.Keypair.random()      # throwaway, testnet-only, in-memory
    recipient = sdk.Keypair.random()  # throwaway, testnet-only, in-memory
    fund_with_friendbot(payer.public_key)
    fund_with_friendbot(recipient.public_key)

    server = sdk.Server(HORIZON_TESTNET)
    account = server.load_account(payer.public_key)
    tx = (
        sdk.TransactionBuilder(account, TESTNET_PASSPHRASE, base_fee=100)
        .append_payment_op(recipient.public_key, sdk.Asset.native(), amount_xlm)
        .add_text_memo(memo)
        .set_timeout(60)
        .build()
    )
    tx.sign(payer)  # secret stays in memory; never returned or stored
    result = server.submit_transaction(tx)
    return {
        "network": "testnet",
        "payer_public_key": payer.public_key,
        "recipient_public_key": recipient.public_key,
        "amount_xlm": amount_xlm,
        "memo": memo,
        "tx_hash": result["hash"],
        "ledger": result.get("ledger"),
        "explorer": f"https://stellar.expert/explorer/testnet/tx/{result['hash']}",
    }
