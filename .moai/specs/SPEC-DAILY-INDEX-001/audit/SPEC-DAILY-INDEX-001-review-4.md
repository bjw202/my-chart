# SPEC Review Report: SPEC-DAILY-INDEX-001
Iteration: 4 (scoped re-audit after the user-decision revision, spec.md 0.4.0). Note: this is past the 3-iteration cap in the Retry Loop Contract. It was run as the confirming pass for the revision that applied the user's Q1 to Q4 decisions, so it is an explicit orchestrator escalation outcome, not a silent fourth drift.
Verdict: PASS
Overall Score: 0.97 arithmetic / 0.974 harmonic (iteration 3: 0.95 / 0.949; Tier L PASS threshold 0.85 per spec-workflow.md § SPEC Complexity Tier). The score rose, so there is no STOP signal.

Reasoning context ignored per M1 Context Isolation. Only the SPEC artifacts (spec, plan, acceptance, design, research, progress) and the repository were read.

## Must-Pass Results
- [PASS] MP-1 REQ number consistency: spec.md has 19 REQ definition lines, L111-L117 (REQ-DIX-001..007), L121-L128 (008..015), L132-L134 (016..018) and L138 (019). The distinct-id scan returns exactly REQ-DIX-001..019, with no gap, duplicate or padding drift. acceptance.md has 20 headings, AC-DIX-001..020, contiguous. No REQ id cited in acceptance/plan/design/research/progress lacks a definition in spec.md. spec.md cites AC-DIX-021/022 only at L27 and L144, inside the historical renumbering notes, which is acceptable.
- [PASS] MP-2 GEARS/EARS compliance (judged on the `REQ-XXX` requirement layer in spec.md only; the Given-When-Then entries are `AC-XXX` verification-layer items and were not graded here). Every REQ uses ubiquitous "shall" (`해야 한다`), When, While or shall-not forms, for example L111 ubiquitous, L112 When, L115 shall not, L124 While, L125 When, L132 ubiquitous, L138 ubiquitous plus shall not. A scan for REQ lines lacking an obligation verb returned empty. A scan for weak modality (`할 수 있다`, `권장`, `적절`, `합리`) in L111-L138 returned empty. REQ-DIX-015 (L128) is a condition-introduced shall sentence with a shall-not; it is acceptable.
- [PASS] MP-3 YAML frontmatter: all 12 canonical fields present (field-count grep = 12) with correct types, at L2-L13. `version: "0.4.0"` is quoted semver; created and updated are ISO dates; `priority: P1`; `lifecycle: spec-anchored`; `tags` is a comma string; `phase: "v0.6.0 target"` is a release label, not a lifecycle token. No snake_case alias. The optional `tier: L` and `related_specs` are allowed. The SSOT id regex `^SPEC-[A-Z][A-Z0-9]+-[0-9]{3}$` read literally would reject two-segment domains, but `moai spec lint spec.md` run here printed "No findings — all SPEC documents are valid", consistent with sibling SPECs such as SPEC-MARKET-BREADTH-001.
- [N/A] MP-4 language neutrality: the SPEC is scoped to one Python and TypeScript project and is not template-bound, so it auto-passes.
- [PASS] MP-5 D7 cross-SPEC: references found in the SPEC set are SPEC-MARKET-BREADTH-001 (status: completed), SPEC-SECTOR-GRID-001 (completed), SPEC-SMA5-FILTER-001 (`Implemented`), SPEC-RS-LINE-001 (table-style metadata, Status Planned; no superseded, retired or archived text found) and SPEC-VALUE-LEADERS-001. The last is not in this worktree's `.moai/specs`, but it exists in the t34 worktree (`/Users/byunjungwon/orca/workspaces/my_chart/t34/.moai/specs/SPEC-VALUE-LEADERS-001`). That is the D7-5 SHOULD-level "not found here" case and it is explained by plan.md §H. No referenced SPEC is retired, superseded or archived, so there is no BLOCKING finding.
- [PASS] MP-6 D8 cross-platform: `grep -c syscall` on spec.md, plan.md, acceptance.md, design.md and research.md = 0 for all five. D8-4 auto-PASS.
- [PASS] MP-7 clarification gate: `grep -rn 'NEEDS CLARIFICATION' --exclude-dir=audit .` in the SPEC folder returned nothing (exit 1), and `grep -n '\[NEEDS CLARIFICATION' plan.md research.md` returned nothing (exit 1). Prior D15 is resolved: plan.md §B now records Q1 to Q4 as DECIDED (L27-L65) and research.md §7 item 10 is marked resolved (L95). The copies of the earlier reports under `audit/` still carry the marker as history, outside the scoped files.

## Category Scores (0.0-1.0, rubric-anchored)
| Dimension | Score | Rubric Band | Evidence |
|-----------|-------|-------------|----------|
| Clarity | 0.95 | between 0.75 and 1.0, nearer 1.0 | Single-interpretation definitions: §3.0 (L98-L107) windows, counted days, invalid volume and tolerance rule; REQ-DIX-010 (L123) and REQ-DIX-012 (L125) now state how skipped days count; REQ-DIX-019 (L138) fixes the single-definition boundary. Residual: REQ-DIX-015 leaves the per-index-null and insufficient-history display undefined (D27). |
| Completeness | 1.0 | 1.0 | HISTORY L20-L27; WHY L29-L54; WHAT/design L56-L94; requirements L96-L138; acceptance pointer L140-L144; PRESERVE L146-L151; Out of Scope with four `### Out of Scope — <topic>` H3 headings, each with `-` bullets (L155-L176). All 12 frontmatter fields. Tier L artifact set is complete: spec, plan, acceptance, design, research, plus progress. |
| Testability | 0.95 | between 0.75 and 1.0, nearer 1.0 | Every AC fixture is a literal and I re-derived the numbers independently (table below). Residual: AC-DIX-018(3) uses a broad grep (D32), the empty-table clause has no AC (D28), and the KOSPI-failure path is not tested (D29). |
| Traceability | 1.0 | 1.0 | REQ to AC and AC to REQ, both directions, hold with no orphan or uncovered item (matrix below). |

### Traceability matrix (derived from the acceptance.md L14-L247 headings and the L277-L288 table)
REQ-001 to AC-001; 002 to AC-002; 003 to AC-003; 004 to AC-005; 005 to AC-004, 019, 020; 006 to AC-006, 019; 007 to AC-001; 008 to AC-007, 018; 009 to AC-007, 008, 013, 018; 010 to AC-009, 013, 018; 011 to AC-010; 012 to AC-009, 011; 013 to AC-012; 014 to AC-013, 020; 015 to AC-014; 016 to AC-013, 015, 018; 017 to AC-016; 018 to AC-017, 018 (the table lists AC-018 for REQ-018; AC-018 itself covers the single-definition REQ-019, a harmless extra reference); 019 to AC-018. All 19 REQs are covered. All 20 ACs map to an existing REQ. AC-019 and AC-020 map to the §5 PRESERVE contract and the REQs named in their headings.

## Verification performed (independent, not copied from progress.md)

### Renumbering and stale references
`grep -nE 'RS_Line_KOSDAQ|M4|ContextBar|REQ-DIX-02x|AC-DIX-02[1-9]|REQ-DIX-019~022|AC-DIX-018~02'` across the five SPEC files finds only (a) historical notes (spec.md L27, L144, plan.md L10, L33-L37, L79, L86, L91, L120, L127, L163), (b) the Q1=A preservation statements ("do not add `RS_Line_KOSDAQ`", spec.md L94, L149, L169), (c) acceptance.md L238-L245, where `RS_Line_KOSDAQ` and `ContextBar.tsx` appear as the rejected-path examples of AC-DIX-019, and (d) research.md L45, a code fact about the existing screen. No live requirement, AC or file-list entry still depends on the removed M4, the removed REQ/AC numbers or a ContextBar alternative. Renumbering is consistent. The §4 sentence at spec.md L142 states the REQ and AC counts (19 / 20) correctly.

### Tier L rule check (spec-workflow.md § SPEC Complexity Tier, rule text read in this session)
The ceilings are independent: Tier M 16 / 16, Tier L 25 / 25. REQ 19 and AC 20 both exceed 16 and both are at or below 25, so Tier L is the correct tier by the stated rule; file count (12) and milestones (3) are correctly not cited as the basis (spec.md L142, plan.md L21). `tier: L` is recorded; the five-artifact set exists; the 0.85 threshold used here is the Tier L value.

### AC-DIX-019 allow-list regex versus the plan file list
Run in this session: all 18 allowed paths (the 12 changed files in plan.md §D, including `CHANGELOG.md`, plus the six SPEC documents) pass the regex (0 rejected). Seven reject samples (`tests/test_rs_line.py`, `tests/test_daily.py`, `backend/tests/test_market_regime_api.py`, `my_chart/analysis/sector_advanced.py`, the existing `MarketPhaseCard.test.tsx`, `ChartCell.tsx`, `ContextBar.tsx`) are all rejected (7 lines out). The three AC-019 commands and the AC-018(3) grep give empty output (exit 1) on the current tree, so each is satisfiable and none is pre-broken by existing code. `git diff --name-only main...HEAD` is currently clean against the allow-list.

### The "no `_DAILY_COLS` change" claim (code read)
Holds. `my_chart/db/daily.py:37-47` defines the 32-column tuple. `_ensure_daily_table` (daily.py:59-96) creates only `stock_prices`, and the ALTER loop at L90-L95 touches only `stock_prices`. The INSERT at L276 is `INSERT OR REPLACE INTO stock_prices ({column_list})` built from `_DAILY_COLS`. A separate `index_prices` table is outside that tuple, the CREATE statement and the value tuple. `tests/test_daily.py:23-27` asserts `len(_DAILY_COLS) == 32`, so it passes unmodified. `_fetch_daily_stock(company, start, kospi_close)` at L122-L125 is untouched by the design, and its existing RS_Line tests (`tests/test_rs_line.py:169,189,209,244`) call it directly, not `price_daily_db`. The `weekly.py:355` claim holds: `_fetch_one_stock, comp, kospi, start` passes KOSPI to every stock. No reader enumerates tables via `sqlite_master` in application code, so a new table is not seen by existing readers.

AC-006's 3-row fixtures are workable: the existing test `test_rs_line_formula_close_divided_by_kospi` already gets 3 rows back from `_fetch_daily_stock` (NaN indicators are stored as floats), and `price_naver` returns a datetime-indexed OHLCV frame (price.py:79-91), matching AC-001's fixture format.

### Code citations spot-verified (21 checked, 19 exact, 2 off)
Exact: daily.py:37-47, :59-96, :90-95 (loop), :122-125, :152, :171/173, :196, :244, :259/263, :276 (INSERT); weekly.py:342-346, :355; market_service.py:30, :99-101, :160-178 (try/except 161-178, call at :165); backend/routers/market.py:24-30 (503 conversion at :27-:30); backend/schemas/market.py:83-88 (six top-level fields); MarketOverview.tsx:58-65 (props passed to MarketPhaseCard); tests/test_market_api.py:136-137 and :200; tests/conftest.py:71-72 (`hermetic_db_paths`); pyproject.toml:57 (`testpaths = ["tests"]`); config.py:44 and deps.py:10; frontend/package.json:10 (`tsc -b`); test_rs_line.py:140 (`_make_stock_df`), L169/189/209/244 (lambda stubs); meta_service.py:201, :305; sector_advanced.py:447; universe.py:105-107 (`GROUP BY Name`); daily_filters.py:30-52 (date-wide read with no Name filter). Off: plan.md:109 cites `test_daily.py:25-29`, but the test spans L23-L27 (D30); the `:27` citations elsewhere are right.

### Independent re-derivation of the fixtures
I implemented the §3.0 and REQ definitions from scratch in a throwaway script (`/private/tmp/claude-501/-Users-byunjungwon-orca-workspaces-my-chart-t35/bb6456fa-5e51-445b-87fb-6ae39b02f5af/scratchpad/rederive.py`) and ran it. Every documented expectation matched.

| Fixture | Documented | Re-derived |
| --- | --- | --- |
| AC-007 main (D1 = 2026-10-19; D30 = 2026-11-27) | count 3, dates 11-17, 11-19, 11-27, skipped 0 | 3, same dates, skipped 0 |
| AC-007 mutants | no-volume 4 (adds 11-25), no-drop 4 (adds 11-23), both 5, 20-day average 2 | 4, 4, 5, 2 (11-17, 11-27), all as stated |
| AC-007 R1 / R2 | R1 1 (`11-27`), R2 0 | 1, 0 |
| AC-009 V★ / V7 | `2026-11-06`; V7 skipped 2 | 2026-11-06; V7 skipped 2 and FTD kept (skipped days count toward rise-day number) |
| AC-009 V1, V2, V3, V4 | none | None for all four |
| AC-009 V5 / V6 | V5 `11-06`, V6 none; 810/800-1 = 0.012499999999999956 | `2026-11-06` and None; the float value confirmed (tolerance needed) |
| AC-013 KOSPI | 2 dist (11-24, 11-25), peak 10-19, trough 11-25, dd -0.1045, in_correction true, FTD null, skipped 0 | all identical |
| AC-013 KOSDAQ | 1 dist (11-25), peak 10-20, trough 11-25, dd -0.104, true | all identical |
| AC-018 override table, 8 rows | drop 0.26% gives KOSPI 0 / KOSDAQ 1; 0.5% gives 0 / 0; pressure 2 gives true / false; window 3 gives 1 / 1; min drawdown 12% gives false / false; peak window 20 gives peak 11-27, no trough; FTD rise 1.0% on V6 gives 11-06; range 6-7 on V5 gives none | each row reproduced exactly |
| AC-011 A / B / B′ / C | skipped 1 / 2 / 2 / 1, distribution 0, FTD none | 1, 2, 2, 1; 0; None |
| AC-017 (a) | order A(D25), E(D30), F(D30), K(D32), B(D35); none {C, G} | identical |
| AC-017 (b) | order [K(D32)]; none {A} | identical |
| AC-017 (c) incl. T | order [S(D295)]; none {T}; mutant bases 100 / 130 | identical, and the mutant arithmetic (D29..D280 gives 120; D49..D280 gives 100 so D291; no limit gives 130 so no arrival) is consistent |
| AC-016 | A +0.125, B -0.125, C 0.0 (KOSPI-based would be +0.125), simple-difference mutant +0.10 | consistent by hand calculation |
| AC-015 (a), (c), (d), (f) | -0.2 / -0.04 / -0.25 inclusive boundary / 252 window excludes the 2000 | consistent by hand calculation (the 253rd-from-base day is position N-252, outside the 252 window) |

Dates were verified: D1 = 2026-10-19 (Monday) as consecutive weekdays gives D15 = 11-06, D22 = 11-17, D24 = 11-19, D27 = 11-24, D28 = 11-25, D30 = 11-27, matching every date literal.

### Prior-defect regression check (iteration 3 optional items)
- D15 (MP-7 clarification gate): RESOLVED. Zero markers outside `audit/` (grep evidence above); plan.md §B and research.md §7 item 10 rewritten as DECIDED.
- D23 (REQ-010 "may" phrasing): RESOLVED. REQ-010 (L123) is now all-obligation phrasing and ends with "값 없음으로 내야 한다".
- D24 (skipped days and rise-day count): RESOLVED. L123 says skipped days still count toward the rise-day number, and V7 (acceptance.md L90-L91, L93) covers it (re-derived: skipped 2, FTD `11-06`).
- D25 (empty reference interval in REQ-018): RESOLVED. L134 says no close in the interval means value-none, and AC-017 (c) adds stock T (re-derived).
- D26 (AC-007/009 background days unlisted): RESOLVED. AC-007 lists every day D1..D30 (L63-L65) and the AC-009 common base plus each variant gives the full D1..D30 series (L84-L90).

## Defects Found (structured defect-list)
No blocking defect, no must-pass failure. Everything below is optional per M6 and none is required for the PASS.

D27. REQ-015-PARTIAL-AND-INSUFFICIENT-DISPLAY — spec.md:L128; acceptance.md:L149-L154 — REQ-DIX-014 creates two display states that REQ-DIX-015 and AC-DIX-014 do not cover: an index item that is null while the other is present (`regime.kosdaq` null, AC-013 (5)), and an item whose `distribution_count` is null with `reason = insufficient_history` (REQ-DIX-011). AC-014 tests only "both present" and "regime null". An implementation could render `undefined`/`NaN` or crash in those states without failing any AC. Severity: minor — Class: optional — Required fix: add one sentence to REQ-DIX-015 (for example "an index with no item or with `reason` set shows `없음` or the reason, not a number") and one extra AC-014 case; or leave it to run-phase judgement, since the TypeScript type `number | null` already forces handling at compile time.

D28. REQ-014-EMPTY-TABLE-UNTESTED — spec.md:L127; acceptance.md:L140 — REQ-DIX-014 says `regime` is null when `index_prices` "does not exist or is empty", but AC-013 (4) tests only the missing-table case. An implementation returning `{kospi: null, kosdaq: null}` for an existing zero-row table would pass every AC. Severity: minor — Class: optional — Required fix: add a case (4b) to AC-013 with an existing empty `index_prices`, expecting `regime` null.

D29. AC-003-KOSPI-FAILURE-UNTESTED — acceptance.md:L28-L33 — AC-DIX-003 simulates only a KOSDAQ failure. The KOSPI failure is the path coupled to RS_Line (the existing `daily.py:256-263` behavior: warn, continue, RS_Line becomes NULL, stocks still load), and spec.md §5 PRESERVE names it. A regression that aborts the load on a KOSPI error is not caught. Severity: minor — Class: optional — Required fix: add a second Given to AC-003: KOSPI raises, so stocks load, `index_prices` has KOSDAQ rows only, `RS_Line` is NULL for all stocks, and a warning mentions `KOSPI`.

D30. CITATION-OFF-BY-TWO — plan.md:L109 — cites `tests/test_daily.py:25-29` for `test_daily_cols_has_32_elements`; the function spans L23-L27 (assert at L27, which the other citations give correctly). Harmless to the verdict. Severity: minor — Class: optional — Required fix: change to `test_daily.py:23-27`.

D31. FRONTEND-REGIME-OPTIONALITY-UNPINNED — spec.md:L127-L128; plan.md:L84-L85 — nothing says whether `MarketOverviewResponse.regime` is optional in `frontend/src/types/market.ts`. AC-DIX-020 (3) forbids editing existing tests, and existing typed fixtures (`frontend/src/types/__tests__/market.test.ts:44`, `frontend/src/contexts/__tests__/MarketContext.test.tsx:15`, `frontend/src/components/ContextBar/ContextBar.test.tsx:16-32`, `frontend/src/api/__tests__/market.test.ts:15`) build `MarketOverviewResponse` objects without `regime`; `tsc -b` references `tsconfig.test.json`. A required `regime` field would then fail the typecheck. The precedent `sector_alerts?:` (market.ts:72) shows the safe form. I did not read `tsconfig.test.json`, so whether those fixtures are in the build is unconfirmed, but AC-020 (2) would catch it at run time. Severity: minor — Class: optional — Required fix: add a plan.md note that the frontend type must be `regime?: RegimeData | null`.

D32. AC-018(3)-GREP-BROADNESS — acceptance.md:L223 — the pattern `0\.002|0\.0125|0\.05` also matches unrelated numbers such as `10.05` or `0.0500`, and excludes only `#`-prefixed lines, so a docstring mentioning a value counts as a hit. The AC asks for "all hits within one contiguous block", so a harmless docstring hit could make it fail for the wrong reason. The text already admits integer thresholds are covered only by the override tests. Severity: minor — Class: optional — Required fix: use word-boundary patterns such as `(^|[^0-9.])0\.002([^0-9]|$)`, or state that docstring and comment hits are ignored.

## Regression Check (Iteration 2+)
Defects from the previous iteration (review-3):
- D15 (MP-7 gate, user decision): RESOLVED — zero markers outside `audit/`, Q1-Q4 recorded as DECIDED.
- D23: RESOLVED — spec.md:L123.
- D24: RESOLVED — spec.md:L123 + acceptance.md V7 (L90-L93).
- D25: RESOLVED — spec.md:L134 + acceptance.md AC-017 (c) with T (L199-L200).
- D26: RESOLVED — acceptance.md L63-L65 and L84-L90 full literal series.
Score trend: 0.75 (iteration 1), 0.875 (iteration 2), 0.95 (iteration 3), 0.97 (iteration 4). No regression, so no STOP signal.

## Recommendation
PASS. The SPEC is ready for the Implementation Kickoff Approval human gate; this PASS never substitutes for that gate. Evidence per must-pass criterion is above (MP-1 id scan, MP-2 verb scan, MP-3 `moai spec lint` clean, MP-5 per-SPEC status read, MP-6 syscall count 0, MP-7 zero markers). Optional items D27-D32 can be folded in during run-phase or by one short manager-spec pass; none changes a requirement, an expected value or the tier.

Gaps (not observed, per verification-claim-integrity §3.4): (1) No `audit_model` setting exists under `.moai/config`, so no cross-backend (codex or GLM) second opinion was requested and none was run; this verdict is Claude-only. (2) The frontend commands (`vitest`, `tsc -b`) were not run; `frontend/node_modules` is absent, so D31 is a code-reading risk, and `tsconfig.test.json` and `MarketPhaseCard.tsx` were not read in detail. (3) The re-derivation script is my own implementation of the SPEC's textual definitions, so it proves the numbers are consistent with the definitions as written, not that the future implementation matches. (4) `sector_metrics.py:247`, `ContextBar.tsx:45-58` and the t34 plan line citations in plan.md §H were not re-read. (5) No test or implementation exists yet, so every AC command is an unexecuted specification.
Residual risk: the 252-day and 4-7 integer thresholds are verified only by the override tests (no grep can single-source them); the function-contract REQs 017 and 018 have no consumer in this SPEC (an accepted user decision, Q4).
