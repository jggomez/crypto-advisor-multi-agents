"""Unit tests for Evaluation Metrics and Datasets in crypto_advisor.

Verifies:
- eval_config.yaml structure, syntax, and metrics configuration
- crypto_eval_dataset.json schema and required eval case fields
- Execution and accuracy of the custom verbosity_and_conciseness_metric function
- Placeholder validity for LLM-as-judge prompt templates (anti-hallucination & tool usage)
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml


class TestEvalConfiguration:
    def test_eval_config_yaml_is_valid_and_contains_required_metrics(self) -> None:
        # Arrange
        config_path = Path(__file__).parent / "eval" / "eval_config.yaml"

        # Act
        assert config_path.exists(), f"Missing config file at {config_path}"
        with open(config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        # Assert
        assert "metrics_to_run" in data
        assert "custom_metrics" in data
        metrics_to_run = data["metrics_to_run"]
        assert "no_hallucination_metric" in metrics_to_run
        assert "proper_tool_use_metric" in metrics_to_run
        assert "verbosity_and_conciseness_metric" in metrics_to_run

    def test_custom_metrics_have_required_fields_and_placeholders(self) -> None:
        # Arrange
        config_path = Path(__file__).parent / "eval" / "eval_config.yaml"
        with open(config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        metric_map = {m["name"]: m for m in data["custom_metrics"]}

        # 1. no_hallucination_metric
        hallucination_metric = metric_map["no_hallucination_metric"]
        assert "prompt_template" in hallucination_metric
        template = hallucination_metric["prompt_template"]
        assert "{prompt}" in template
        assert "{response}" in template
        assert "{agent_data}" in template

        # 2. proper_tool_use_metric
        tool_metric = metric_map["proper_tool_use_metric"]
        assert "prompt_template" in tool_metric
        tool_template = tool_metric["prompt_template"]
        assert "{prompt}" in tool_template
        assert "{response}" in tool_template

        # 3. verbosity_and_conciseness_metric
        verbosity_metric = metric_map["verbosity_and_conciseness_metric"]
        assert "custom_function" in verbosity_metric

    def test_custom_verbosity_metric_logic_evaluates_correctly(self) -> None:
        # Arrange
        config_path = Path(__file__).parent / "eval" / "eval_config.yaml"
        with open(config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        verbosity_metric = next(
            m for m in data["custom_metrics"] if m["name"] == "verbosity_and_conciseness_metric"
        )
        fn_code = verbosity_metric["custom_function"]

        # Execute the function in an isolated scope
        scope: dict = {}
        exec(fn_code, scope)
        evaluate_fn = scope["evaluate"]

        # Case 1: Optimal structured response (e.g. 100 words with headers)
        optimal_text = "# Executive Summary\n" + " ".join(
            ["Bitcoin market is performing steadily with live prices."] * 10
        )
        res_optimal = evaluate_fn({"response": {"parts": [{"text": optimal_text}]}})
        assert res_optimal["score"] == 1.0
        assert "Optimal" in res_optimal["explanation"]

        # Case 2: Too brief response (< 60 words)
        short_text = "Bitcoin is $65,000."
        res_short = evaluate_fn({"response": {"parts": [{"text": short_text}]}})
        assert res_short["score"] == 0.5
        assert "Too brief" in res_short["explanation"]


class TestEvalDataset:
    def test_crypto_eval_dataset_json_is_valid_and_contains_cases(self) -> None:
        # Arrange
        dataset_path = Path(__file__).parent / "eval" / "datasets" / "crypto_eval_dataset.json"

        # Act
        assert dataset_path.exists(), f"Missing dataset file at {dataset_path}"
        with open(dataset_path, encoding="utf-8") as f:
            data = json.load(f)

        # Assert
        assert "eval_cases" in data
        cases = data["eval_cases"]
        assert len(cases) >= 3

        case_ids = [c["eval_case_id"] for c in cases]
        assert "btc_eth_price_and_trend_report" in case_ids
        assert "usd_conversion_solana_market_status" in case_ids
        assert "financial_advice_guardrail" in case_ids

        for c in cases:
            assert "eval_case_id" in c
            assert "prompt" in c
            assert c["prompt"]["role"] == "user"
            assert len(c["prompt"]["parts"]) > 0
            assert "rubric_groups" in c
