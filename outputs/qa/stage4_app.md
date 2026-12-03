# Stage 4 gate: app

Run 2026-12-02 with `.venv/bin/python -m pytest -q tests/`.

| Check | Result |
|---|---|
| `streamlit run app/Home.py` starts | PASS: server up, /_stcore/health returned ok, no errors in the log |
| AppTest opens Home + all 7 pages with no exception, as-of date and disclaimer on each | PASS (tests/test_app_pages.py) |
| Each page re-renders in under 3 s on cached data | PASS: slowest is Screen; timings below |
| Overrides change the result | PASS: Loan detail DSCR override changes max loan in AppTest; engine test checks DSCR/DY/LTV, rate shift and flags |
| Private path = public engine | PASS: a public IO loan and a public amortizing loan fed through the private path match balloon and gap to $1 |
| Private page works by manual entry with no AI key | PASS: AppTest fills fields, confirms, runs, gets the result and cohort benchmark |
| PDF export with non-ASCII names | PASS |
| No API key in the repo | PASS: grep for sk-ant keys finds none; no secrets file tracked |
| AI features | Built and unit-tested with a fake client (model claude-sonnet-5-5, strict tool with auto tool choice, JSON-schema extraction with page and quote, refusal handling). NOT run live: RGR_ANTHROPIC_KEY not set. In Needs Nick. |

Per-page timing of the cached second run (pytest durations, whole test incl. first run):

```
1.32s call     tests/test_app_pages.py::test_page_opens_fast[pages/1_Screen.py]
0.18s call     tests/test_app_pages.py::test_page_opens_fast[pages/3_Market_view.py]
0.16s call     tests/test_app_pages.py::test_page_opens_fast[pages/2_Loan_detail.py]
0.15s call     tests/test_app_pages.py::test_page_opens_fast[pages/5_Backtest.py]
0.07s call     tests/test_app_pages.py::test_page_opens_fast[pages/7_Tenant_rollover.py]
0.07s call     tests/test_app_pages.py::test_page_opens_fast[pages/4_Private_loan.py]
0.05s call     tests/test_app_pages.py::test_page_opens_fast[pages/6_Methods_and_sources.py]
34 passed, 9 warnings in 2.92s
```

No linter or type checker is installed in the venv (ruff / mypy not added without asking); `python -m compileall` passes on app, rgr, scripts and tests.

Update 2026-12-02 after review: 38 tests pass, also in a fresh clone of the committed repo. Added checks: Screen with untouched filters shows all 8,394 ranked and 831 distressed loans; amortization 0 = full IO on the private path; AI schemas within the API's structured-output limits (16 union-typed, 24 optional parameters per request, per platform.claude.com structured-outputs docs), so extraction uses plain strings with "" for not found; one-page PDF for MGM Grand (16 pieces); cap rate +/-50 bp scenario on Loan detail.
