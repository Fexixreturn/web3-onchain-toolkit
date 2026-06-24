#!/usr/bin/env python3
"""
web3-onchain-toolkit — small, dependency-light helpers for reading Ethereum
on-chain state with web3.py: ERC-20 metadata & balances, native ETH balance,
Uniswap-V2 spot price from pool reserves, recent Transfer events, and gas.

No private keys, no signing — read-only. Works against any public RPC.

Usage:
    python onchain.py token   0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48
    python onchain.py balance 0xA0b8...eB48 0x47ac0Fb4F2D84898e4D9E7b4DaB3C24507a6D503
    python onchain.py eth     0xab5801a7d398351b8be11c439e05c5b3259aec9b
    python onchain.py pool    0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc
    python onchain.py transfers 0xA0b8...eB48 --blocks 500
    python onchain.py gas
"""
import argparse
import os

from web3 import Web3

DEFAULT_RPC = os.environ.get("ETH_RPC", "https://ethereum-rpc.publicnode.com")

# Minimal ABIs — only the read functions we call.
ERC20_ABI = [
    {"name": "name", "outputs": [{"type": "string"}], "inputs": [], "stateMutability": "view", "type": "function"},
    {"name": "symbol", "outputs": [{"type": "string"}], "inputs": [], "stateMutability": "view", "type": "function"},
    {"name": "decimals", "outputs": [{"type": "uint8"}], "inputs": [], "stateMutability": "view", "type": "function"},
    {"name": "totalSupply", "outputs": [{"type": "uint256"}], "inputs": [], "stateMutability": "view", "type": "function"},
    {"name": "balanceOf", "outputs": [{"type": "uint256"}], "inputs": [{"name": "a", "type": "address"}],
     "stateMutability": "view", "type": "function"},
]
PAIR_ABI = [
    {"name": "getReserves", "inputs": [], "stateMutability": "view", "type": "function",
     "outputs": [{"type": "uint112"}, {"type": "uint112"}, {"type": "uint32"}]},
    {"name": "token0", "outputs": [{"type": "address"}], "inputs": [], "stateMutability": "view", "type": "function"},
    {"name": "token1", "outputs": [{"type": "address"}], "inputs": [], "stateMutability": "view", "type": "function"},
]
# keccak256("Transfer(address,address,uint256)")
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def connect(rpc=DEFAULT_RPC):
    w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 20}))
    if not w3.is_connected():
        raise SystemExit(f"cannot connect to RPC: {rpc}")
    return w3


def _erc20(w3, token):
    return w3.eth.contract(address=Web3.to_checksum_address(token), abi=ERC20_ABI)


def token_info(w3, token):
    c = _erc20(w3, token)
    dec = c.functions.decimals().call()
    return {
        "address": Web3.to_checksum_address(token),
        "name": c.functions.name().call(),
        "symbol": c.functions.symbol().call(),
        "decimals": dec,
        "total_supply": c.functions.totalSupply().call() / 10 ** dec,
    }


def token_balance(w3, token, holder):
    c = _erc20(w3, token)
    dec = c.functions.decimals().call()
    raw = c.functions.balanceOf(Web3.to_checksum_address(holder)).call()
    return {"symbol": c.functions.symbol().call(), "balance": raw / 10 ** dec, "raw": raw}


def eth_balance(w3, addr):
    wei = w3.eth.get_balance(Web3.to_checksum_address(addr))
    return {"address": Web3.to_checksum_address(addr), "eth": w3.from_wei(wei, "ether"), "wei": wei}


def uniswap_v2_price(w3, pair):
    c = w3.eth.contract(address=Web3.to_checksum_address(pair), abi=PAIR_ABI)
    r0, r1, _ = c.functions.getReserves().call()
    t0, t1 = c.functions.token0().call(), c.functions.token1().call()
    d0 = _erc20(w3, t0).functions.decimals().call()
    d1 = _erc20(w3, t1).functions.decimals().call()
    s0 = _erc20(w3, t0).functions.symbol().call()
    s1 = _erc20(w3, t1).functions.symbol().call()
    a0, a1 = r0 / 10 ** d0, r1 / 10 ** d1
    return {
        "pair": Web3.to_checksum_address(pair),
        "reserves": {s0: a0, s1: a1},
        f"{s1}_per_{s0}": (a1 / a0) if a0 else None,
        f"{s0}_per_{s1}": (a0 / a1) if a1 else None,
    }


def recent_transfers(w3, token, blocks=500, limit=20):
    latest = w3.eth.block_number
    logs = w3.eth.get_logs({
        "fromBlock": latest - blocks, "toBlock": latest,
        "address": Web3.to_checksum_address(token), "topics": [TRANSFER_TOPIC]})
    dec = _erc20(w3, token).functions.decimals().call()
    out = []
    for lg in logs[-limit:]:
        frm = "0x" + lg["topics"][1].hex()[-40:]
        to = "0x" + lg["topics"][2].hex()[-40:]
        amt = int(lg["data"].hex(), 16) / 10 ** dec
        out.append({"block": lg["blockNumber"], "from": Web3.to_checksum_address(frm),
                    "to": Web3.to_checksum_address(to), "amount": amt})
    return {"scanned_blocks": blocks, "found": len(logs), "showing": out}


def gas(w3):
    g = w3.eth.gas_price
    out = {"block": w3.eth.block_number, "gas_price_gwei": round(w3.from_wei(g, "gwei"), 3)}
    try:
        base = w3.eth.get_block("latest")["baseFeePerGas"]
        out["base_fee_gwei"] = round(w3.from_wei(base, "gwei"), 3)
    except Exception:
        pass
    return out


def main():
    p = argparse.ArgumentParser(description="Read Ethereum on-chain state (read-only, web3.py).")
    p.add_argument("--rpc", default=DEFAULT_RPC, help="JSON-RPC endpoint")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("token").add_argument("address")
    b = sub.add_parser("balance"); b.add_argument("token"); b.add_argument("holder")
    sub.add_parser("eth").add_argument("address")
    sub.add_parser("pool").add_argument("pair")
    t = sub.add_parser("transfers"); t.add_argument("token"); t.add_argument("--blocks", type=int, default=500)
    sub.add_parser("gas")
    a = p.parse_args()

    w3 = connect(a.rpc)
    import json
    if a.cmd == "token":
        res = token_info(w3, a.address)
    elif a.cmd == "balance":
        res = token_balance(w3, a.token, a.holder)
    elif a.cmd == "eth":
        res = eth_balance(w3, a.address)
    elif a.cmd == "pool":
        res = uniswap_v2_price(w3, a.pair)
    elif a.cmd == "transfers":
        res = recent_transfers(w3, a.token, a.blocks)
    elif a.cmd == "gas":
        res = gas(w3)
    print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
