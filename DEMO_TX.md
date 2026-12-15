# Verified Stellar testnet transaction

- Network: Stellar testnet (friendbot-funded throwaway accounts; no real funds,
  no private keys stored or printed — keys existed only in process memory)
- Action: round-1 arisan pot payout, 100 test XLM, memo `AO1:r1:8bfb8547`
- Tx hash: `4b8ff788b4032ed4c31beb51283e47ccde8eba95d75fb53f30717182bf04ddc3`
- Ledger: 6258462
- Payer (public): `GBWS3EJWCCNLEPOZZHA2TDNBPKJ54WM3NHXLHOSQHLOBDMKOY4YFVJS6`
- Recipient (public): `GA7BDWAIXAKHNYW2FWMWIY5YSVDNZYMQ5HRXYO36EFHGKRLHRSAHVEZI`
- Explorer: https://stellar.expert/explorer/testnet/tx/4b8ff788b4032ed4c31beb51283e47ccde8eba95d75fb53f30717182bf04ddc3
- Reproduce: `pip install -r requirements.txt && python3 -m arisan_orbit live`
  (mints a fresh throwaway pair + fresh tx hash each run)

Note: Stellar testnet resets periodically (a reset was scheduled 16 Dec 2026);
if this hash no longer resolves, re-run the command above and replace this file.
