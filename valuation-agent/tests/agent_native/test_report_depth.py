"""Focused acceptance tests for company-specific report depth and fidelity."""

import importlib.util
import json
import subprocess
import sys

from valuation_agent.installer import bundled_skill_dir


SCRIPTS_DIR = bundled_skill_dir() / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _evidence_packet():
    return {
        "schema_version": "evidence_packet.v1",
        "ticker": "ACME",
        "company": "Acme Networks",
        "run_mode": "autonomous_researched",
        "source_families": [{"family": "annual_report", "status": "checked"}],
        "sources_checked": [{"source_url": "https://example.com/annual", "source_date": "2026-01-15", "status": "used"}],
        "evidence_items": [
            {
                "evidence_id": "annual_segments",
                "driver": "revenue_growth",
                "source_title": "Acme annual report",
                "source_url": "https://example.com/annual",
                "source_date": "2026-01-15",
                "evidence_summary": "Network subscriptions supply recurring revenue while hardware remains cyclical.",
                "direction": "mixed",
                "confidence": "high",
                "assumption_implication": "Use consolidated growth while disclosure remains incomplete.",
                "allowed_to_affect_autonomous_recalculation": False,
                "model_action": "report explanation only",
            }
        ],
    }


def _revealed(*, questions=True, falsifiers=True):
    question_rows = (
        [{"question_id": "semantic_demand", "plan_order": 0, "driver": "revenue_growth", "question": "Can subscriptions offset hardware cyclicality?"}]
        if questions
        else []
    )
    falsifier_rows = (
        [{"question_id": "semantic_demand", "driver": "revenue_growth", "falsifier": "Subscription retention weakens."}]
        if falsifiers
        else []
    )
    return {
        "schema_version": "revealed_thesis.v1",
        "source_type": "guided_answer_trail",
        "plan_id": "acme_guided_refinement",
        "status": "resolved",
        "investment_thesis": "revenue growth: Subscriptions offset hardware cyclicality.",
        "framing_questions": question_rows,
        "selected_interpretations": [],
        "driver_mappings": [],
        "evidence": [],
        "coherence_caveats": [],
        "falsifiers": falsifier_rows,
        "decisions": [],
    }


def _valuation(projection_years=15, returned_years=15):
    count = returned_years + 2
    revenues = [100.0 + year * 10 for year in range(count)]
    return {
        "projectionYears": projection_years,
        "companyDTO": {
            "estimatedValuePerShare": 40.0,
            "price": 30.0,
            "priceAsPercentageOfValue": -25.0,
            "pvCFOverNext10Years": 200.0,
            "pvTerminalValue": 800.0,
            "valueOfOperatingAssets": 1000.0,
            "cash": 100.0,
            "debt": 200.0,
            "valueOfEquity": 900.0,
            "numberOfShares": 22.5,
            "terminalCashFlow": 75.0,
            "terminalValue": 1100.0,
        },
        "financialDTO": {
            "lastProjectionYearIndex": returned_years,
            "terminalYearIndex": returned_years + 1,
            "revenues": revenues,
            "revenueGrowthRate": [None] + [10.0] * (count - 1),
            "ebitOperatingMargin": [20.0] * count,
            "ebitOperatingIncome": [value * 0.2 for value in revenues],
            "fcff": [None] + [10.0 + year for year in range(1, count)],
            "pvFcff": [0.0] + [8.0 + year for year in range(1, count)],
        },
        "terminalValueDTO": {"growthRate": 2.5, "costOfCapital": 8.0, "returnOnCapital": 12.0},
    }


def _data(**overrides):
    data = {
        "company": "Acme Networks",
        "ticker": "ACME",
        "currency": "USD",
        "valuation": {**_valuation(), "point": {"value_per_share": 40.0}},
        "market_price": 30.0,
        "evidence_packet": _evidence_packet(),
        "assumptions": {
            "requested": {"revenue_growth": 10.0, "wacc": 9.0},
            "mapped": {"compoundAnnualGrowth2_5": 10.0},
            "unsupported": {"wacc": {"status": "explicit_scenario_required"}},
            "effective": {"revenue_growth": 10.0, "wacc": 8.0},
        },
        "prose": {
            "investment_thesis": "Recurring network subscriptions support the selected consolidated growth path, but hardware cyclicality limits confidence.",
            "framing_questions": ["Which revenue stream can sustain the consolidated growth path?"],
            "analysis_sections": [
                {
                    "id": "subscription-engine",
                    "kind": "segment",
                    "title": "Subscriptions, hardware, and the consolidated model",
                    "body": "The annual report separates subscriptions from hardware. The valuation remains consolidated and the revenue growth assumption stands in for their combined path.",
                    "evidence_refs": ["annual_segments"],
                    "assumption_refs": ["revenue_growth"],
                }
            ],
            "terminal_value": "Terminal value depends on subscriptions becoming the steadier part of the consolidated business.",
            "projection_takeaway": "The full path shows when revenue scale arrives and whether cash flow follows it.",
            "valuation_bridge_takeaway": "Terminal value supplies most operating-asset value; cash and debt then reconcile to common equity.",
            "what_would_change_the_view": ["Subscription retention", "Hardware order volatility"],
        },
        "revealedThesis": _revealed(),
        "baselineUseStatus": "segment_evidence_insufficient",
        "segmentAware": False,
        "segmentCount": 0,
    }
    data.update(overrides)
    return data


def test_structured_sections_render_in_authored_order_with_evidence_and_assumptions():
    build_report = _load("build_report")
    data = _data()

    assert build_report.validate_report_structure(data) == []
    assert build_report.validate_model_prose_basis(data) == []
    markdown = build_report.build_report_markdown(data)

    assert "## Subscriptions, hardware, and the consolidated model" in markdown
    assert "## Business Story" not in markdown
    assert "`annual_segments`" in markdown
    assert "report explanation only" in markdown
    assert "revenue growth — effective 10.0" in markdown
    assert markdown.index("## Subscriptions, hardware") < markdown.index("## Projection Walk")
    assert "Market price premium/(discount) to estimated value | -25.0%" in markdown


def test_blank_canonical_rows_fall_back_with_origin_and_terminal_commentary_survives():
    build_report = _load("build_report")
    data = _data(revealedThesis=_revealed(questions=False, falsifiers=False))
    markdown = build_report.build_report_markdown(data)

    assert "Which revenue stream can sustain" in markdown
    assert "not recorded as guided user choices" in markdown
    assert "Subscription retention" in markdown
    assert "not recorded as user-selected falsifiers" in markdown
    assert "## Terminal Value" in markdown
    assert "Terminal value depends on subscriptions" in markdown
    assert "Recurring network subscriptions support" in markdown


def test_unknown_refs_and_invented_segment_forecasts_fail_before_render(tmp_path):
    data = _data()
    data["prose"]["analysis_sections"][0]["evidence_refs"] = ["missing_evidence"]
    data["prose"]["analysis_sections"][0]["assumption_refs"] = []
    data["prose"]["analysis_sections"][0]["body"] = "The segment forecast targets margin expansion."

    result = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "build_report.py"), "--out-dir", str(tmp_path / "out"), "--no-open"],
        input=json.dumps(data),
        text=True,
        capture_output=True,
    )

    assert result.returncode == 1
    output = json.loads(result.stdout)
    assert output["reason"] == "report_structure_errors"
    reasons = " ".join(finding["reason"] for finding in output["findings"])
    assert "unknown evidence reference" in reasons
    assert "modeled segment claims require both" in reasons


def test_segment_forecast_requires_effective_assumption_but_business_target_wording_is_allowed():
    build_report = _load("build_report")
    unsupported = _data()
    unsupported["assumptions"]["effective"].pop("revenue_growth")
    unsupported["assumptions"]["unsupported"] = {
        "revenue_growth": {"status": "explicit_scenario_required"}
    }
    unsupported["prose"]["analysis_sections"][0]["body"] = (
        "The segment forecast targets revenue growth."
    )

    findings = build_report.validate_report_structure(unsupported)
    assert any("unsupported assumption reference: revenue_growth" in item["reason"] for item in findings)

    ordinary = _data()
    ordinary["prose"]["analysis_sections"][0]["title"] = "Target customers and distribution"
    ordinary["prose"]["analysis_sections"][0]["body"] = (
        "The target customer group is small businesses reached through distributors."
    )
    ordinary["prose"]["analysis_sections"][0]["assumption_refs"] = []
    assert build_report.validate_report_structure(ordinary) == []


def test_referenced_evidence_requires_provenance_and_permission_status():
    build_report = _load("build_report")
    data = _data()
    item = data["evidence_packet"]["evidence_items"][0]
    item.pop("source_date")
    item.pop("allowed_to_affect_autonomous_recalculation")

    findings = build_report.validate_report_structure(data)

    assert any(
        "evidence reference lacks validated provenance or permission status: annual_segments"
        in finding["reason"]
        for finding in findings
    )


def test_full_and_partial_projection_horizons_are_explicit_in_markdown_and_html():
    build_report = _load("build_report")
    renderer = _load("render_report_html")
    full = _data()
    markdown = build_report.build_report_markdown(full)
    html = renderer.build_html(markdown, "Acme", "Acme Networks", "ACME", "now", report_data=full)

    assert "| Year 15 |" in markdown
    assert "Year 15" in html
    assert "Projection coverage is partial" not in markdown

    partial_valuation = _valuation(projection_years=15, returned_years=10)
    partial = _data(valuation={**partial_valuation, "point": {"value_per_share": 40.0}})
    partial_markdown = build_report.build_report_markdown(partial)
    assert "| Year 10 |" in partial_markdown
    assert "| Year 11 |" not in partial_markdown
    assert "returned series support through Year 10" in partial_markdown
    assert "15-year horizon" in partial_markdown

    mismatched_valuation = _valuation(projection_years=15, returned_years=15)
    mismatched_valuation["financialDTO"]["fcff"] = mismatched_valuation["financialDTO"]["fcff"][:11]
    mismatched_valuation["financialDTO"]["pvFcff"] = mismatched_valuation["financialDTO"]["pvFcff"][:11]
    mismatched = _data(valuation={**mismatched_valuation, "point": {"value_per_share": 40.0}})
    mismatched_markdown = build_report.build_report_markdown(mismatched)
    mismatched_html = renderer.build_html(
        mismatched_markdown, "Acme", "Acme Networks", "ACME", "now", report_data=mismatched
    )
    assert "| Year 10 |" in mismatched_markdown
    assert "| Year 11 |" not in mismatched_markdown
    assert "returned series support through Year 10" in mismatched_markdown
    assert "Returned chart series cover through Year 10" in mismatched_html


def test_selected_but_unapplied_answers_are_disclosed():
    build_report = _load("build_report")
    revealed = _revealed()
    revealed["decisions"] = [
        {
            "framing_question": "Should legal risk change the discount rate?",
            "selected_choice": "B",
            "driver": "risk_wacc",
            "mapped_effect": {"status": "mapped", "field": "wacc", "value": 9.0, "source": "base"},
        }
    ]
    data = _data(revealedThesis=revealed)
    markdown = build_report.build_report_markdown(data)

    assert "## Selected And Applied Assumptions" in markdown
    assert "Not applied: explicit_scenario_required" in markdown


def test_selected_value_that_differs_from_effective_value_is_not_called_applied():
    build_report = _load("build_report")
    revealed = _revealed()
    revealed["decisions"] = [
        {
            "framing_question": "How durable is growth?",
            "selected_choice": "A",
            "driver": "revenue_growth",
            "mapped_effect": {"status": "mapped", "field": "revenue_growth", "value": 12.0, "source": "high"},
        }
    ]
    data = _data(revealedThesis=revealed)
    data["assumptions"]["effective"]["revenue_growth"] = 10.0
    markdown = build_report.build_report_markdown(data)

    assert "Not applied as selected; effective value is 10.0" in markdown


def test_authored_synopsis_must_overlap_each_visible_selected_interpretation():
    build_report = _load("build_report")
    revealed = _revealed()
    revealed["decisions"] = [
        {
            "question_id": "semantic_demand",
            "framing_question": "Can subscriptions offset hardware cyclicality?",
            "selected_interpretation": "Subscriptions offset hardware cyclicality.",
        }
    ]
    data = _data(revealedThesis=revealed)
    data["prose"]["investment_thesis"] = "Unrelated commodity pricing drives the entire conclusion."

    findings = build_report.validate_report_structure(data)

    assert any("synopsis is not reconciled with selected interpretation" in item["reason"] for item in findings)
