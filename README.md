# 🤖 agent-portfolio-manager

> AI agent that auto-rebalances portfolios across Base DeFi protocols.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Base](https://img.shields.io/badge/Chain-Base-0052FF.svg)](https://base.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Overview

**agent-portfolio-manager** is an autonomous AI agent that monitors and auto-rebalances crypto portfolios on [Base](https://base.org) — Coinbase's Ethereum L2. It integrates with major DeFi protocols (Aerodrome, Morpho, Moonwell, Uniswap V3) and uses [Base MCP](https://docs.base.org/agents) for secure wallet operations.

### Key Features

- 🔄 **Auto-Rebalancing** — Monitors portfolio drift and triggers rebalances based on configurable thresholds
- 📊 **Multi-Protocol Support** — Aerodrome DEX, Morpho Blue lending, Moonwell lending, Uniswap V3
- 🧠 **Strategy Engine** — Pluggable strategies: target allocation, yield-optimized, risk-parity
- 🔐 **Base MCP Integration** — All transactions go through Base MCP with user approval via Base Account
- 📈 **Analytics Dashboard** — Real-time portfolio tracking, P&L, gas cost analysis
- ⚡ **B20 Token Support** — Native support for Base's B20 token standard (Rust precompiles)
- 🛡️ **Risk Controls** — Slippage limits, max position sizes, gas price guards, circuit breakers

## 🏗️ Architecture

```
agent-portfolio-manager/
├── src/
│   ├── agent.py              # Main agent loop & orchestrator
│   ├── portfolio/
│   │   ├── tracker.py        # Portfolio state tracking & valuation
│   │   ├── analyzer.py       # Drift detection & analytics
│   │   └── rebalancer.py     # Rebalance execution engine
│   ├── protocols/
│   │   ├── base_client.py    # Base chain RPC client
│   │   ├── aerodrome.py      # Aerodrome DEX integration
│   │   ├── morpho.py         # Morpho Blue lending
│   │   ├── moonwell.py       # Moonwell lending
│   │   ├── uniswap_v3.py     # Uniswap V3 swaps & positions
│   │   └── price_feed.py     # Multi-source price aggregation
│   ├── strategies/
│   │   ├── base_strategy.py  # Strategy interface
│   │   ├── target_alloc.py   # Fixed target allocation
│   │   ├── yield_optimized.py # Maximize yield across lending
│   │   └── risk_parity.py    # Risk-parity weighted allocation
│   └── utils/
│       ├── config.py         # Configuration management
│       ├── logger.py         # Structured logging
│       └── math_utils.py     # Financial math helpers
├── config/
│   ├── default.yaml          # Default configuration
│   └── strategies/           # Strategy-specific configs
├── tests/                    # Test suite
├── docs/                     # Documentation
└── scripts/                  # Utility scripts
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- [Base MCP](https://docs.base.org/agents/quickstart) connected to your AI assistant
- Base Account with funds on Base mainnet

### Installation

```bash
git clone https://github.com/your-org/agent-portfolio-manager.git
cd agent-portfolio-manager

# Install with uv
uv sync

# Or with pip
pip install -e ".[dev]"
```

### Configuration

```bash
# Copy default config
cp config/default.yaml config/local.yaml

# Edit with your settings
# - Set your Base RPC URL
# - Configure target allocations
# - Set risk parameters
```

### Running the Agent

```bash
# Start the portfolio agent
python -m src.agent --config config/local.yaml

# Run in dry-run mode (no actual transactions)
python -m src.agent --config config/local.yaml --dry-run

# Run a single rebalance check
python -m src.agent --config config/local.yaml --once
```

### Base MCP Integration

Register as a Base MCP custom plugin (`mcp_config.json`):

```json
{
  "mcpServers": {
    "portfolio_manager": {
      "command": "python",
      "args": ["-m", "src.agent", "--mcp-mode"],
      "env": {
        "BASE_RPC_URL": "https://mainnet.base.org",
        "STRATEGY": "target_allocation"
      }
    }
  }
}
```

## 📊 Supported Protocols

| Protocol | Type | Operations |
|----------|------|------------|
| **Aerodrome** | DEX (AMM) | Swap, LP positions, veAERO voting |
| **Uniswap V3** | DEX (CLMM) | Swap, concentrated liquidity positions |
| **Morpho Blue** | Lending | Supply, borrow, rate optimization |
| **Moonwell** | Lending | Supply, borrow, collateral management |

## 🧠 Strategies

### Target Allocation
Maintains fixed percentage allocations per asset. Triggers rebalance when any asset drifts beyond the configurable threshold (default: 5%).

### Yield Optimized
Dynamically allocates to the highest-yielding lending positions across Morpho and Moonwell. Considers supply APY, rewards, and gas costs.

### Risk Parity
Weights positions inversely to their volatility, ensuring equal risk contribution from each asset.

## ⚙️ Configuration

```yaml
# config/default.yaml
agent:
  check_interval_seconds: 300    # Check every 5 minutes
  dry_run: false                  # Set true to simulate only

portfolio:
  wallet_address: ""              # Your Base Account address
  chain: "base"

strategy:
  name: "target_allocation"
  rebalance_threshold: 0.05      # 5% drift triggers rebalance
  min_trade_usd: 10              # Skip trades below $10
  
  target_allocation:
    ETH: 0.40
    USDC: 0.30
    cbETH: 0.20
    DAI: 0.10

risk:
  max_slippage: 0.005             # 0.5% max slippage
  max_gas_price_gwei: 5           # Skip if gas > 5 gwei
  max_single_trade_usd: 10000    # Max single trade size
  circuit_breaker_loss_pct: 0.10  # Halt if portfolio drops 10%

protocols:
  rpc_url: "https://mainnet.base.org"
  aerodrome:
    router: "0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43"
  uniswap_v3:
    router: "0x2626664c2603336E57B271c5C0b26F421741e481"
    quoter: "0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a"
  morpho:
    address: "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
  moonwell:
    comptroller: "0xfBb21d0380bEE3312B33c4353c8936a0F13EF26C"
```

## 🔐 Security

- **No private key storage** — All transactions are executed via Base MCP → Base Account with user approval
- **Slippage protection** — Configurable max slippage per trade
- **Gas guards** — Skips rebalancing when gas prices are elevated
- **Circuit breakers** — Halts operations if portfolio value drops significantly
- **Dry-run mode** — Test strategies without executing real transactions

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run strategy backtests
python scripts/backtest.py --strategy target_allocation --days 30
```

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
