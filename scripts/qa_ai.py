"""Live test of the two AI calls (needs RGR_ANTHROPIC_KEY): one OM extraction and five query-box questions.

Records what came back, the usage fields of every API response, and the cost at the published Claude Sonnet 5.5
price ($2 / 1M input, $10 / 1M output; Claude API reference pricing table cached 2026-11-03). Writes
data/interim/ai_test_raw.json (for the QA note) and prints a summary. The key is never printed or written.
Usage: python scripts/qa_ai.py PATH_TO_PDF
"""
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr import ai

PRICE_IN, PRICE_OUT = 2.00 / 1e6, 10.00 / 1e6
QUERIES = [
    "2021 multifamily loans in Texas maturing before 2029",
    "office loans over $50M with hidden stress",
    "retail loans in the New York metro with a refi gap over 25% of the balloon",
    "hotel loans maturing in the next 24 months with stale value",
    "loans whose sponsor is Blackstone",  # not a screen field: should change nothing
]


def recording_client(real):
    """Same interface as the SDK client for the one method rgr.ai uses; keeps every response."""
    log = []

    def create(**kw):
        t = time.perf_counter()
        r = real.beta.messages.create(**kw)
        log.append((r, time.perf_counter() - t))
        return r
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create))), log


def usage(resp, secs):
    u = resp.usage
    cost = (u.input_tokens + (u.cache_creation_input_tokens or 0) * 1.25 + (u.cache_read_input_tokens or 0) * 0.1) * PRICE_IN + u.output_tokens * PRICE_OUT
    fell_back = any(getattr(e, "type", "") == "fallback_message" for e in (getattr(u, "iterations", None) or []))
    return {"model": resp.model, "stop_reason": resp.stop_reason, "input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                "cache_read": u.cache_read_input_tokens, "cache_write": u.cache_creation_input_tokens, "fallback_ran": fell_back,
                "seconds": round(secs, 1), "cost_usd": round(cost, 4)}


def main(pdf):
    real = ai.make_client()
    if real is None:
        raise SystemExit(ai.NOT_CONFIGURED)
    client, log = recording_client(real)
    out = {"extraction": None, "queries": []}
    data = Path(pdf).read_bytes()
    try:
        result, msg = ai.extract([(Path(pdf).name, data)], client=client)
        out["extraction"] = {"file": Path(pdf).name, "message": msg, "result": result, "usage": usage(*log[-1]) if log else None}
    except Exception as e:  # noqa: BLE001 - record any error and continue: the query tests are independent
        out["extraction"] = {"file": Path(pdf).name, "error": f"{type(e).__name__}: {e}"}
    for q in QUERIES:
        n = len(log)
        try:
            f, msg = ai.query_to_filters(q, "2026-12-01", client=client)
            out["queries"].append({"query": q, "filters": f, "message": msg, "usage": usage(*log[-1]) if len(log) > n else None})
        except Exception as e:  # noqa: BLE001 - record any error and continue
            out["queries"].append({"query": q, "error": f"{type(e).__name__}: {e}"})
    (ROOT / "data/interim/ai_test_raw.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:12000])


if __name__ == "__main__":
    main(sys.argv[1])
