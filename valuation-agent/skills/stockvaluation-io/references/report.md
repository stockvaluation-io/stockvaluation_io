# Report: Builder, Linter, Artifact

The final report is assembled by code, not written from a template. Run `{baseDir}/scripts/build_report.py` with one JSON file containing the run's structured data plus the named model-written prose fields. The builder owns section order, data-populated tables, and the single no-advice line ("Educational analysis only. This is not financial advice."). Sections without underlying data are omitted entirely — the builder never writes "Unavailable" filler. The prose linter (`{baseDir}/scripts/prose_lint.py`, rules in `{baseDir}/scripts/prose_lint_rules.json`) runs inside the builder and blocks rendering on error-level findings: banned generic-AI phrases, process narration, prohibited recommendation language, and empty tables.

```bash
python3 {baseDir}/scripts/build_report.py --input report_data.json --out-dir tmp/valuation-reports/<slug>
```

Output: `report_data.json`, `report.md`, and `index.html`. The HTML artifact is a designed local report packet: it keeps the Markdown report intact while adding a thesis-led first screen, value-per-share card, company-analysis cards, market-expectation context, weak-basis banner, and local visuals when structured data is available. By default, `build_report.py` opens `index.html` in the user's default browser after writing it. Use `--no-open` or `STOCKVALUATION_OPEN_REPORT=0` for CI, automation, or tests. Always return the clickable `index.html` link after the final report; skip the artifact only when local file creation is unavailable, and say so. The builder rejects model-written prose that contains numeric values not found in the structured report data, allowing normal rounding and compact units such as `$422.5B`, `$1.92T`, `30.4%`, and `3.55x`. Unknown evidence or assumption references, malformed nested narrative fields, and modeled segment claims without both evidence and supported assumptions also block rendering.

## Visible Spine (owned by the builder)

Valuation View (case status plus point or range, market price when returned), Investment Thesis, Framing Questions, Revealed Thesis Trail, Valuation Thesis, then either the ordered `analysis_sections` supplied for this business or the legacy Business Story/Growth/Profitability/Reinvestment/Risk block. The remaining spine is What The Price Would Need (only when service diagnostics or priced-in expectations exist), Priced-In Expectations, Sensitivity Analysis from `pricedInExpectations.grid`, Projection Walk (the full returned horizon), Valuation Bridge and Terminal Value (when raw company/terminal DTOs are supplied), Key Assumptions, Selected And Applied Assumptions, Guided Judgment, What Would Change The View, Basis Warnings, Data Limits, Evidence Register, Bottom Line, and Sources. When an assumption came from segment-quantile anchors, describe it in prose as filing-based segment mix plus Damodaran industry quantiles — not as a filing fact and not as a recommendation. Do not show peer comparisons unless the data exists and the user explicitly asks.

The HTML renderer follows the legacy StockValuation result-page grammar from the old frontend: dark surfaces, green `#20DF7F` accent, compact metric cards, story cards, data tables with right-aligned numeric cells, chart wrappers with fixed responsive heights, and sensitivity heatmaps from deterministic grid data. Charts are generated only from structured report data and must include title, unit label, every returned projection-year label, and a takeaway. If returned arrays do not cover the declared horizon, the report states where coverage ends. `priceAsPercentageOfValue` is labeled as market-price premium/(discount) to estimated value because estimated value is its denominator; do not merge it with the separately based model-versus-market gap.

When the run reports `segment_evidence_insufficient`, the report may still explain disclosed business lines through `analysis_sections` with exact `evidence_refs`. It must keep the valuation consolidated and state what the consolidated assumptions represent. A modeled segment forecast, segment margin, segment growth path, or segment value requires both applicable evidence and a supported returned `assumption_ref`; sourced revenue alone does not authorize invented segment economics.

## What The Model Writes

Only the `prose` fields — plain, company-specific educational analysis; analyze the company, never narrate the workflow:

| Field | Content |
| --- | --- |
| `investment_thesis` | The authored narrative synopsis used in the visible thesis and first screen. It must agree with selected interpretations and effective assumptions. If it cannot be supported, omit it and the builder will show an incomplete-basis message. |
| `investment_thesis_decision_refs` | With a resolved revealed thesis, the exact question ids for every visible selected decision summarized by `investment_thesis`; the set must match the canonical trail. |
| `investment_thesis_assumption_refs` | Effective assumption fields used by those visible decisions; non-effective or unsupported fields fail validation. |
| `framing_questions` | Company-specific research questions tied to returned drivers, evidence, and unresolved judgment. No minimum; keep only material questions. |
| `valuation_thesis` | The longer Damodaran-style narrative that connects business story to value drivers and the current price hurdle |
| `analysis_sections` | Preferred ordered company-specific sections. Each object has `id`, `kind`, `title`, `body`, `evidence_refs`, and `assumption_refs`; kinds are `business`, `segment`, `growth`, `profitability`, `reinvestment`, or `risk`. Titles and section selection follow the business, not a heading bank. |
| `business_story` | What the company does and the economic story the valuation rests on |
| `growth` | What the revenue path assumes and the evidence behind it |
| `profitability` | The margin path and what maturity looks like |
| `reinvestment` | Capital intensity and what growth costs |
| `risk` | Discount-rate context and company-specific risks |
| `terminal_value` | How the terminal assumptions fit the business story; rendered alongside the returned terminal table when present |
| `projection_takeaway` | Adjacent to the projection table and revenue chart: explain scale, timing, cash-flow conversion, reinvestment, and any partial returned coverage |
| `valuation_bridge_takeaway` | Adjacent to the bridge: explain operating assets, terminal dependence, cash, debt, other claims, and common-equity value without price-implied attribution |
| `sensitivity_takeaway` | A short explanation of what the returned grid says about the drivers that matter most |
| `what_would_change_the_view` | Three to five metrics or events to monitor, without recommendation language |
| `bottom_line` | The compressed conclusion: what the value rides on and what remains unresolved |

Each material analysis section should connect: business mechanism → applicable evidence → selected/effective assumption → cash-flow or value implication → strongest limitation or contrary evidence. Cite facts near the claim and include their exact evidence ids in `evidence_refs`. Use the returned effective assumption fields in `assumption_refs`; never create another assumption store. When segment modeling is unsupported, explain the disclosed businesses and the consolidated proxy without fabricating a sum-of-the-parts result.

Style: professional, restrained, prose-first with compact supporting tables; setup → tension → insight → resolution. Combine story and numbers, make market-implied/priced-in data the central tension when returned, and discuss the actual mechanisms behind growth, margins, capital efficiency, risk, and key takeaways. Every number in model-written prose must come from structured report data or a returned source artifact; the builder blocks unsupported numeric prose. No hype, no unsupported confidence words, no recommendation language, no internal terms (`MCP`, `structuredContent`, `sourceQualityGate`, `mechanical baseline`) unless the user asks for audit/debug detail.

## Input JSON Shape

```json
{
  "company": "...", "ticker": "...", "currency": "USD",
  "valuation": {"point": {"value_per_share": 0.0}}
               // or {"range": {"low": 0.0, "high": 0.0, "unresolved_drivers": ["..."]}},
  "case_status": "user_refined_scenario | evidence_constrained_base | diagnostic_baseline | unresolved_range",
  "market_price": 0.0,
  "prose": {"investment_thesis": "...",
            "investment_thesis_decision_refs": ["semantic_question_id"],
            "investment_thesis_assumption_refs": ["revenue_growth"],
            "framing_questions": ["..."],
            "valuation_thesis": "...",
            "analysis_sections": [{"id": "...", "kind": "growth", "title": "...", "body": "...",
              "evidence_refs": ["evidence-id"], "assumption_refs": ["revenue_growth"]}],
            "terminal_value": "...", "projection_takeaway": "...",
            "valuation_bridge_takeaway": "...", "sensitivity_takeaway": "...",
            "what_would_change_the_view": ["..."], "bottom_line": "..."},
  "evidence_packet": {"evidence_items": [{"evidence_id": "...", "source_url": "...",
            "source_date": "...", "evidence_summary": "...", "driver": "...",
            "allowed_to_affect_autonomous_recalculation": false,
            "model_action": "report explanation only"}]},
  "assumptions": {"requested": {}, "mapped": {}, "unsupported": {}, "effective": {}},
  "market_implied_diagnostics": {"rows": [{"assumption": "...", "required_value": "...", "note": "..."}]},
  "key_assumptions": [{"driver": "...", "value": 0.0, "unit": "percent", "source": "anchor:base"}],
  "guided_judgment": [{"question": "...", "driver": "...", "answer": "...", "source": "anchor:base"}],
  "weak_basis_warnings": ["..."],
  "data_limits": ["..."],
  "sources": [{"title": "...", "url": "...", "date": "..."}],
  "audit": {"workflow_state": {"gates": {}}, "source_class": "primary_filing",
            "skill_version": "...", "service_version": "...", "mcp_version": "..."}
}
```

Populate the structured fields only from MCP tool output and run state (`workflow_state`, `guidedAnswerRecord`, `revealedThesis`, `reportContext`, anchor sets, `valuationRange`, evidence items, sources). Copy a validated packet from `reportContext.evidencePacket` to `evidence_packet`, and the final response's requested/mapped/unsupported/effective buckets to `assumptions`. If validation failed, keep `reportContext.rejectedEvidencePacket` and `evidenceValidation` in the limitations or saved report-data trail; never promote the rejected packet to `evidence_packet`. This reporting context cannot authorize a model change. Use the range form whenever the last valuation response carried `valuationRange`; never collapse a range into a single number yourself.

## Judgment Rules

- Choose the main case from the Scenario Book: the user-refined scenario when guided refinement completed; otherwise the evidence-constrained base with the bypasses stated; if no clean case exists, say so in `bottom_line` and explain the blockers in plain English.
- Do not show the internal mechanical model value in the default report; challenged diagnostic values appear only after the user continues with caveats or asks for detail, labeled as challenged and diagnostic.
- Diagnostic scenarios stay diagnostic: market-implied or sensitivity runs belong in `market_implied_diagnostics`, never blended into the headline valuation.
- Keep raw JSON (plans, audit packets, Scenario Book) out of the report unless the user asks for audit/debug detail.
- Educational use only; the builder inserts the single no-advice line — do not add recommendation language anywhere (`no-advice-policy.md` controls).
