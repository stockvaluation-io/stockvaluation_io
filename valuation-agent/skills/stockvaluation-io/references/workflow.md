# Workflow: Gates, Guided Refinement, Prospectus Mode

The server enforces ordering (run state, gate refusals, anchored values, range output). This file keeps the judgment: what to show the user at each stop and how to record decisions.

## Evidence Review Gate

After research, segment discovery, and driver-specific evidence classification, stop and show a compact human review before any guided question or report. The gate is a human review of the evidence base, not a recommendation and not financial advice.

Show, in plain investor-readable prose and compact tables: company and ticker, core financial source and quality, sources checked with dates, driver-specific evidence, segment evidence and limitations, material recent context, data gaps, conflicts, and which items are supported model changes vs report-only vs unsupported. Do not show internal labels (`Source quality gate`, `Segment baseline`, `Important caveat`), mechanical baseline values, or raw status names.

Ask the user to approve, correct, add sources, or continue with caveats. Record the outcome on the next tracked call via `gate_records` (`approved` / `corrected` / `caveated`; bypasses need an explicit user request and reason). User corrections are not external evidence unless source-backed and processed through the evidence rules.

### Source-Quality Stops

- `sec_*_yahoo_fallback`: stop immediately after source selection. Say SEC primary source was expected but unavailable and Yahoo-normalized fallback is available; ask the user to continue with Yahoo-normalized fallback, retry the primary source, or stop. Do not run anything further first.
- `primary_adapter_not_supported_yahoo_normalized`: not an SEC failure. Say no supported deterministic primary-filing adapter covers this listing; run the company-report cross-check, then ask the user to continue after company-report cross-check, correct/add sources, or stop.
- Do not present a generic `approve` prompt as sufficient for either source-quality decision.

## Guided Refinement

Run guided refinement in every default flow after the evidence gate clears. Plan with `stockvaluation.plan_guided_questions` (pass the `run_id`; the server attaches anchor sets so choices A/B/C are the server-computed low/base/high values and the default is always the base anchor).

- Before planning, convert each material, supported research tension into a non-numeric `framing_fork.v1` when the evidence permits. Its causal question and A/B/C stories must be specific to this business; preserve supporting and opposing evidence ids and gaps. Examples for one company must never become a fixed question bank for another. The fork expresses competing interpretations only; the server still owns anchors, bounds, ordering, mappings, and the materiality cap.
- The returned plan is the source of truth: question order, choice meanings, default, and model action. Simplify wording only; never downgrade a `user scenario override` choice or substitute hand-written questions.
- Ask one question at a time; batch mode only when explicitly requested. Ask every material question (hard cap 15, no forced minimum, no filler). If none are material, say so and continue.
- Show `framingQuality` honestly. `semantic` means a validated evidence-linked causal fork survived. `generic` means only canonical anchors were available. Rejected or unmapped framing remains unresolved; never present a generic fallback as company-specific research reasoning.
- Each question card shows: question number and total, company-specific title, business tension, choices table with the default marked, "My analysis" with why the default was selected, evidence used, business impact, model impact, confidence, and reply options (`A`–`D`, `default`, `use defaults`).
- When a question carries `anchor_explanation`, show its source trail before the choices: the summary line, the segment rows (segment -> mapped industry, revenue weight, per-segment low/base/high), the weighted anchors, and any omitted-segment warnings. Use its exact source framing — segment-quantile anchors are "filing-based segment mix plus Damodaran industry quantiles", never simply "from the filing" — and present low/base/high as bounded anchors, never as recommendations. If warnings say the anchor is incomplete, say so.
- A question with `segment_scope` is a per-segment question: its A/B/C are that segment's own industry quantiles and its answer routes into `scenario.segments`. Structured custom D for these: `{"choice":"D","value":[{"segment":"<name>","field":"<driver>","value":<number>}]}`; never average per-segment values into one company number.
- Send the planner only dated, cited, driver-specific evidence items (driver, summary/fact, source_url, source_date, confidence). If the plan reports dropped evidence or `planner_warnings`, retry once with complete metadata before asking the user.
- A question with `requires_user_value: true` has no computable anchor: ask the user for a specific number and submit it through `stockvaluation.apply_guided_answers`, so the run records `source=user_input`. Never invent the number.
- After answers (or `use defaults`), call `stockvaluation.apply_guided_answers` with just the `run_id` and the answers — do not echo the plan back; the server uses its stored copy (`planSource: "run_state"`). For custom D answers, pass the numeric value as `{"choice":"D","value":15.5}` for that question id; do not turn it into prose. This records which anchor or user value actually mapped per driver and clears the guided gate. Then run exactly one final deterministic call: `stockvaluation.recalculate` with `request_policy.mode = "user_refined_scenario"` (ticker) or `stockvaluation.value_prospectus` with `prospectusScenarioCandidate.scenario` (prospectus).
- Preserve the original question wording, selected interpretation, evidence references, and `mapped_effect` in the final report input. Compare selected fields with final `assumptions.effective` and `assumptions.unsupported`; never say every selection was applied merely because it appears in the answer record.
- If the user leaves a material driver unresolved, the server returns a `valuationRange`; report the range and the responsible drivers honestly instead of a point.
- If a visible card says "Question 1 of N" and the user accepts defaults, summarize all remaining default answers; never skip them silently.

Bypass paths (explicit quick/no-questions/automation/smoke-test requests only): record the bypass via `gate_records` with the matching reason, do not fabricate a user-refined scenario, and write the report from the evidence-constrained workflow.

## Prospectus Mode

Use for SEC EDGAR Archives HTML prospectus URLs (IPOs, offerings). Filing-first version of the same workflow; the model and gates are unchanged.

1. `stockvaluation.extract_prospectus` with the filing URL only (never raw HTML).
2. Stop at the extraction review. Before this human gate, use the returned `prospectus.segmentReview` / `packet.segments` proposed mappings when available; the user should approve or correct proposed segment mappings, not start from blank segment judgment. Show a compact review card: what was extracted (company, filing metadata, offering price and basis, share counts, core financials, proposed segment mappings with confidence, score, rationale, row role, warnings, and raw segment candidate tables), what looks usable, what needs review, and a recommended action. Offer the allowed actions from `segmentReview.allowedActions`: approve mappings, correct a mapping, reject a mapping, leave a row unmapped, add sources, or stop. Recommend stop/correct for empty, ambiguous, or low-confidence material segment mappings. Approval is a modeling-input review, not financial advice.
3. After approval/correction call `stockvaluation.value_prospectus` with `review_reference` and `review_status=reviewed`; never rebuild the packet by hand.
4. Read the basis fields before showing any value. `clean_pro_forma_basis` + `clean_valuation_case` is clean. `pro_forma_cash_missing`: post-offering shares require pro-forma cash and net proceeds were not resolved. `gross_proceeds_estimate_only`: only gross proceeds could be inferred — not a clean basis. `challenged_valuation_case`, `dcf.valueVisibility = diagnostic_only`, or `challenged_baseline`: say no clean user-facing valuation was produced; do not show the diagnostic value before evidence review. If the user later continues with caveats or asks for detail, show `dcf.estimatedValuePerShare` only as a clearly labeled challenged diagnostic value. Fallback-default drivers (`prospectus_default_used`, `rd_capitalization_source_missing`, …) mean the DCF ran on defaults — ask for the missing source before treating it as clean.
5. Extraction review is not the evidence review gate and does not replace guided refinement. Continue into the normal flow.
6. Label `priceBasis = offering_price`, source class `primary_filing`, provider `sec-edgar-prospectus`. Never substitute Yahoo/yfinance data or a trading price; the offering price is a price basis, not a recommendation. SEC filing facts are primary; external news cannot override them.
7. Pass material segment candidates to the planner as compact structured rows (name, revenue amount or weight, reviewed mapping fields) — see `segments.md`. After `apply_guided_answers`, verify `prospectusScenarioCandidate.scenario` contains what the user accepted before the final valuation call.

## Scenario Discipline

Auto-recalculate once after `assumption_judgment`; one final user-refined call after guided refinement. Ask before running extra user-requested scenarios. Explicit user scenarios outside guided refinement use `request_policy.mode = "explicit_scenario"` and only contract-supported fields.
