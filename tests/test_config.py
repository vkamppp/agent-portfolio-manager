"""Tests for configuration loading."""

from src.utils.config import Config, load_config


def test_default_config():
    config = Config()
    assert config.agent.check_interval_seconds == 300
    assert config.agent.dry_run is False
    assert config.strategy.name == "target_allocation"
    assert config.risk.max_slippage == 0.005
    assert config.protocols.chain_id == 8453


def test_target_weights_sum():
    config = Config()
    total = sum(config.strategy.target_allocation.weights.values())
    assert abs(total - 1.0) < 0.01


def test_load_config_missing_file():
    # Should return defaults when file doesn't exist
    config = load_config("/nonexistent/path.yaml")
    assert config.agent.check_interval_seconds == 300
