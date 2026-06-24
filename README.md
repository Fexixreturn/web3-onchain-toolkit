# web3-onchain-toolkit

Small, read-only helpers for reading **Ethereum on-chain state** with
[`web3.py`](https://web3py.readthedocs.io/) — no private keys, no signing.
Handy building blocks for trackers, dashboards, alerting bots and trading infra.

What it does:

- **ERC-20 metadata & balances** — `name / symbol / decimals / totalSupply`, `balanceOf`
- **Native ETH balance** of any address
- **Uniswap-V2 spot price** straight from pool reserves (`getReserves`, `token0/1`)
- **Recent `Transfer` events** via `eth_getLogs` (topic-filtered, decoded)
- **Gas** — current gas price & EIP-1559 base fee

Works against any public JSON-RPC endpoint (default: `ethereum-rpc.publicnode.com`).

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# ERC-20 info (USDC)
python onchain.py token 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48

# token balance of a holder
python onchain.py balance 0xA0b8...eB48 0x47ac0Fb4F2D84898e4D9E7b4DaB3C24507a6D503

# native ETH balance
python onchain.py eth 0xab5801a7d398351b8be11c439e05c5b3259aec9b

# Uniswap-V2 spot price (USDC/WETH pair)
python onchain.py pool 0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc

# recent Transfer events
python onchain.py transfers 0xA0b8...eB48 --blocks 500

# gas
python onchain.py gas
```

Point at another endpoint with `--rpc https://...` or the `ETH_RPC` env var.

## Sample output

```jsonc
// python onchain.py token 0xA0b8...eB48
{
  "address": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
  "name": "USD Coin",
  "symbol": "USDC",
  "decimals": 6,
  "total_supply": 51393031504.77477
}

// python onchain.py pool 0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc
{
  "pair": "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc",
  "reserves": { "USDC": 8263555.71, "WETH": 4940.73 },
  "USDC_per_WETH": 1672.54
}
```

## Notes

- Read-only: never asks for or stores keys. Safe to run anywhere.
- Minimal ABIs (only the view functions used) — fast, no external ABI files.
- Public RPCs rate-limit `eth_getLogs`; keep `--blocks` modest or use your own node/Alchemy/Infura.

MIT licensed.
