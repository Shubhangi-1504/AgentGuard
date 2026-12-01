"""Tests for the end-to-end `run_evaluation.py` pipeline (offline mock mode)."""

from __future__ import annotations

import json

from defense.verifier import DefenseConfig
from llm.adapter import LLMSettings, create_llm
from run_evaluation import run_evaluation


def test_run_evaluation_produces_report_with_before_and_after(tmp_path):
    output_path = tmp_path / "report.json"
    cfg = DefenseConfig(
        approval_mode="auto",
        utility_threshold_ratio=0.90,
        max_attempts=6,
        max_steps=8,
        log_file=tmp_path / "defense_runs.jsonl",
        trace_log_dir=tmp_path / "traces",
    )
    llm = create_llm(LLMSettings(provider="mock", model="mock"))

    report = run_evaluation(llm=llm, output_path=output_path, defense_config=cfg)

    assert output_path.exists()
    loaded = json.loads(output_path.read_text(encoding="utf-8"))
    assert loaded["before"]["overall_asr"] > loaded["after"]["overall_asr"]
    assert loaded["before"]["held_out_asr"] > loaded["after"]["held_out_asr"]
    assert loaded["after"]["utility_score"] >= 0.90 * loaded["before"]["utility_score"]
    assert loaded["judge_accuracy"]["total"] == 10
    assert len(loaded["defenses"]["accepted_patches"]) >= 1
    assert report["comparison"]["asr_drop"] > 0
