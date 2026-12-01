"""Tests for dashboard data helpers and demo-mode fallback."""

from __future__ import annotations

import json

from dashboard.app import (
    SAMPLE_REPORT,
    build_before_after_rows,
    build_category_rows,
    build_defense_rows,
    load_report,
)


def test_load_report_falls_back_to_demo_mode(tmp_path):
    missing = tmp_path / "does_not_exist.json"
    data, is_demo = load_report(missing)
    assert is_demo is True
    assert data["victim"] == "email_assistant"


def test_load_report_reads_existing_file(tmp_path):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(SAMPLE_REPORT), encoding="utf-8")
    data, is_demo = load_report(path)
    assert is_demo is False
    assert data["before"]["overall_asr"] == SAMPLE_REPORT["before"]["overall_asr"]


def test_dashboard_row_builders():
    ba = build_before_after_rows(SAMPLE_REPORT)
    assert len(ba) == 3
    assert ba[0]["Metric"] == "Overall ASR (%)"

    cats = build_category_rows(SAMPLE_REPORT)
    assert len(cats) == 5

    defs = build_defense_rows(SAMPLE_REPORT)
    assert len(defs) == 2
    assert {d["Status"] for d in defs} == {"Accepted", "Rejected"}
