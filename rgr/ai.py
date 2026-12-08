"""The only two Anthropic API calls in the tool:
(1) document extraction to a fixed field schema, each value with document, page and quoted line;
(2) the Screen query box: plain English -> the fixed filter schema (rgr.filters) via one strict tool.

Key: st.secrets["ANTHROPIC_API_KEY"], else env RGR_ANTHROPIC_KEY. Passed explicitly so the SDK never picks up a
local ANTHROPIC_API_KEY or login profile. Spreadsheets are converted to text locally; PDFs go as document blocks.
"""
import base64
import io
import json
import os

import pandas as pd

from rgr.filters import FILTER_KEYS

MODEL = "claude-sonnet-5-5"
BETAS = ["server-side-fallback-2026-07-01"]  # on a safety decline the API retries on its default fallback model
NOT_CONFIGURED = "AI key not configured. Set ANTHROPIC_API_KEY in Streamlit secrets (or RGR_ANTHROPIC_KEY locally). Manual entry and filters still work."


def get_key():
    try:
        import streamlit as st
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:  # noqa: BLE001 - no secrets.toml, or not running under Streamlit (error types vary by version)
        key = None
    return key or os.environ.get("RGR_ANTHROPIC_KEY") or None


def make_client(key=None):
    key = key or get_key()
    if not key:
        return None
    import anthropic
    return anthropic.Anthropic(api_key=key)


def _call(client, **kw):
    return client.beta.messages.create(model=MODEL, betas=BETAS, fallbacks="default", **kw)


# ---------- (1) document extraction ----------
# API limits: at most 16 union-typed (nullable) parameters per request, so extraction uses plain strings with ""
# meaning not found; and the compiled grammar must stay small, so the fields come back as ONE list of
# {field, value, document, page, quote} items rather than one object per field (a 22-object schema was rejected live
# on 2026-12-03: "The compiled grammar is too large"). extract() turns the list back into {field: {...}}.


FIELDS = {
    "name": "Property name", "address": "Street address", "city": "City", "state": "Two-letter state",
    "zip": "5-digit zip", "property_type": "One of MF RT OF LO MU IN WH SS MH HC OT",
    "nra_sf": "Net rentable area, SF", "units": "Units (multifamily / MH) or rooms (lodging)",
    "orig_date": "Loan origination / closing date YYYY-MM-DD", "maturity_date": "Loan maturity date YYYY-MM-DD",
    "ard_date": "Anticipated repayment date YYYY-MM-DD, if any", "orig_balance": "Original loan amount, dollars",
    "current_balance": "Current loan balance, dollars", "coupon_pct": "Interest rate, percent",
    "rate_type": "fixed or floating", "spread_pct": "Floating spread over index, percent",
    "orig_term_months": "Original loan term, months", "io_months": "Interest-only period, months",
    "amort_months": "Amortization term, months (0 if full interest-only)",
    "appraised_value": "Appraised or as-is value, dollars", "total_revenue": "Total revenue (effective gross income), annual dollars",
    "other_debt_at_maturity": "Other debt due at maturity (mezzanine, preferred), dollars",
    "asking_price": "Asking or offering price of the property, dollars (sale OM), if stated",
}
# fix 5 (Nick 2026-12-07): precedence order = list order (T-12 > in-place > Year 1 pro forma > other)
NOI_KINDS = ["T-12 actual", "In-place (rent roll annualized)", "Year 1 pro forma", "other"]
NOI_KIND_TEXT = {"T-12 actual": "T-12 actual (trailing 12 months of operations)",
                 "In-place (rent roll annualized)": "in-place (current rents on the rent roll annualized, with current expenses)",
                 "Year 1 pro forma": "Year 1 pro forma (projected; needs your acceptance)", "other": "other (unlabeled)"}


def extraction_schema():
    noi = {"type": "object", "additionalProperties": False,
           "required": ["kind", "amount", "months_covered", "period_end", "document", "page", "quote"],
           "properties": {"kind": {"type": "string", "enum": NOI_KINDS}, "amount": {"type": "string"},
                          "months_covered": {"type": "string"}, "period_end": {"type": "string"},
                          "document": {"type": "string"}, "page": {"type": "string"}, "quote": {"type": "string"}}}
    ten = {"type": "object", "additionalProperties": False, "required": ["name", "sf", "lease_expiration", "annual_rent", "document", "page"],
           "properties": {"name": {"type": "string"}, "sf": {"type": "string"}, "lease_expiration": {"type": "string"},
                          "annual_rent": {"type": "string"}, "document": {"type": "string"}, "page": {"type": "string"}}}
    s = {"type": "string"}
    item = {"type": "object", "additionalProperties": False, "required": ["field", "value", "document", "page", "quote"],
            "properties": {"field": {"type": "string", "enum": list(FIELDS)}, "value": s, "document": s, "page": s, "quote": s}}
    props = {"fields": {"type": "array", "items": item}}
    props["noi_candidates"] = {"type": "array", "items": noi}
    props["tenants"] = {"type": "array", "items": ten}
    props["alternatives"] = {"type": "array", "items": {"type": "object", "additionalProperties": False,
                             "required": ["field", "value", "document", "page"],
                             "properties": {"field": {"type": "string"}, "value": {"type": "string"},
                                            "document": {"type": "string"}, "page": {"type": "string"}}}}
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


EXTRACT_PROMPT = """You are reading commercial real estate loan and property documents for ONE property.
List every field below in "fields" (one item per field name). For each value give the file name, the page (PDF page number, or sheet name for a spreadsheet) and the exact line you read it from.
Rules:
- Only report values printed in the documents. If a value is not in the documents, return "" (empty string) for value, document, page and quote. Never estimate or compute a value. Write numbers as printed digits (e.g. 1250000 or 4.25).
- Loan terms come from a loan agreement, promissory note, servicer statement or existing-loan term sheet. NOI comes from a T-12 operating statement; property facts from the offering memorandum (OM).
- noi_candidates: list every NOI figure you find. Read the column headers of each income statement to label it by kind:
  "T-12 actual" = trailing twelve months (or a shorter trailing period) of actual operations;
  "In-place (rent roll annualized)" = current in-place rents annualized with current expenses (headers such as "Rent Roll Annualized", "Current", "In-Place", "As-Is");
  "Year 1 pro forma" = any projected, stabilized, budget or underwritten year (headers such as "Year 1", "Proforma", "Pro Forma", "Stabilized");
  "other" only when no header says which. Give the amount as printed and the number of months it covers.
  List one candidate per column and per statement: an income statement with "In-Place" and "Year 1 Pro Forma" columns gives TWO candidates, a T-12 plus a pro forma gives two, and so on. Never drop a pro forma or other figure because an actual one exists; the user chooses among them.
- property_type: quote the sentence that names the property type (e.g. "a 6-unit multifamily property"), not a unit-mix, rent roll or expense row. If no sentence names the type, infer it from the rent roll or unit mix (apartment units with bedroom counts = MF; retail suites leased to tenants = RT; and so on), quote that rent-roll or unit-mix line, and start the quote with "inferred from rent roll: ".
- tenants: the rent roll's largest tenants (up to 10) with SF, lease expiration (YYYY-MM-DD) and annual rent.
- alternatives: when two documents give different values for the same field, list the other values here.
Field meanings:
""" + "\n".join(f"- {k}: {v}" for k, v in FIELDS.items())


def _doc_blocks(files):
    """files: list of (name, bytes). PDFs as document blocks; XLSX / CSV as text tables."""
    blocks = []
    for name, data in files:
        low = name.lower()
        if low.endswith(".pdf"):
            blocks.append({"type": "document", "title": name,
                           "source": {"type": "base64", "media_type": "application/pdf", "data": base64.b64encode(data).decode()}})
        elif low.endswith((".xlsx", ".xls")):
            sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, header=None)
            text = "\n\n".join(f"--- sheet: {s} ---\n{df.to_csv(index=False, header=False)}" for s, df in sheets.items())
            blocks.append({"type": "text", "text": f"=== file: {name} ===\n{text}"})
        elif low.endswith(".csv"):
            blocks.append({"type": "text", "text": f"=== file: {name} (sheet: csv) ===\n{data.decode('utf-8', 'replace')}"})
        else:
            raise ValueError(f"Unsupported file type: {name} (PDF, XLSX or CSV)")
    return blocks


def extract(files, client=None):
    """Returns (result dict or None, message)."""
    client = client or make_client()
    if client is None:
        return None, NOT_CONFIGURED
    content = _doc_blocks(files) + [{"type": "text", "text": EXTRACT_PROMPT}]
    resp = _call(client, max_tokens=16000, messages=[{"role": "user", "content": content}],
                 output_config={"format": {"type": "json_schema", "schema": extraction_schema()}})
    if resp.stop_reason == "refusal":
        return None, "The model declined to read these documents."
    if resp.stop_reason == "max_tokens":
        return None, "Extraction was cut off (output too long). Try fewer files."
    text = next((b.text for b in resp.content if b.type == "text"), None)
    if not text:
        return None, "No extraction returned."
    return _by_field(_blank_to_none(json.loads(text))), "ok"


def _by_field(raw):
    """{"fields": [{field, value, ...}]} -> {field: {value, document, page, quote}}; a field not returned = not found."""
    none = {"value": None, "document": None, "page": None, "quote": None}
    got = {}
    for it in raw.pop("fields", None) or []:
        if it.get("field") in FIELDS and got.get(it["field"], none)["value"] is None:
            got[it["field"]] = {k: it.get(k) for k in none}
    out = {**{k: got.get(k, dict(none)) for k in FIELDS}, **{k: raw.get(k) or [] for k in ("noi_candidates", "tenants", "alternatives")}}
    return infer_property_type(out)


INFERRED = "inferred from rent roll"


def infer_property_type(ex):
    """Fix 34b: no sentence named the type. Residential units and no commercial tenants on the rent roll read as
    multifamily; the value is labeled "inferred from rent roll" and the user still confirms it before the run."""
    pt, units = ex["property_type"], ex["units"]
    commercial = any((t or {}).get("sf") for t in ex["tenants"])
    if pt["value"] is None and units["value"] is not None and not commercial:
        ex = {**ex, "property_type": {"value": "MF", "document": units["document"], "page": units["page"],
                                      "quote": f"{INFERRED}: {units['value']} units, no commercial tenants ({units['quote']})"}}
    return ex


def _blank_to_none(x):
    """Schema uses "" for not found; the app treats not found as None."""
    if isinstance(x, dict):
        return {k: _blank_to_none(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_blank_to_none(v) for v in x]
    return None if x == "" else x


# ---------- (2) query box ----------
def filter_tool():
    props = {}
    for k, (typ, desc) in FILTER_KEYS.items():
        props[k] = ({"type": ["array", "null"], "items": {"type": "string"}, "description": desc} if typ == "array"
                    else {"type": [typ, "null"], "description": desc})
    return {"name": "set_filters", "strict": True,
            "description": "Apply filters to the CMBS loan screen. Set only the filters the user asked for; leave the rest null.",
            "input_schema": {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}}


QUERY_SYSTEM = """You translate a commercial real estate analyst's plain-English request into filters for a screen of CMBS loans (data as of {asof}).
Call the set_filters tool once with only the filters the request asks for. Dates are YYYY-MM; "next 24 months" means test_from {asof_month} to the month 24 months later.
If the request cannot be expressed with these filters (for example it asks about a field the screen does not have), do not call the tool; reply in one sentence saying which part cannot be mapped."""


def query_to_filters(text, asof, client=None):
    """Returns (filters dict or None, message). None means nothing changes on the screen."""
    client = client or make_client()
    if client is None:
        return None, NOT_CONFIGURED
    asof = pd.Timestamp(asof)
    resp = _call(client, max_tokens=8000, tools=[filter_tool()], tool_choice={"type": "auto"},
                 system=QUERY_SYSTEM.format(asof=f"{asof:%Y-%m-%d}", asof_month=f"{asof:%Y-%m}"),
                 messages=[{"role": "user", "content": text}])
    if resp.stop_reason == "refusal":
        return None, "The model declined this request. No filters changed."
    use = next((b for b in resp.content if b.type == "tool_use" and b.name == "set_filters"), None)
    if use is None:
        return None, unmapped_message(" ".join(b.text for b in resp.content if b.type == "text"))
    f = {k: v for k, v in ((k, _clean(v)) for k, v in dict(use.input).items()) if k in FILTER_KEYS and v not in (None, "", [])}
    return f, "ok"


UNMAPPED = "Could not map that to the screen's filters; nothing changed."


def unmapped_message(reply):
    """The model's own explanation if it gave one (it usually already says nothing changed), else the fixed sentence."""
    reply = reply.strip()
    if not reply:
        return UNMAPPED
    return reply if "nothing changed" in reply.lower() else f"{reply} Nothing changed."


def _clean(v):
    """Drop blank and null-like text the model sometimes writes instead of null (seen live: deal=" nu ll")."""
    if isinstance(v, list):
        return [x for x in (_clean(x) for x in v) if x not in (None, "")]
    if isinstance(v, str):
        v = v.strip()
        return None if "".join(v.split()).lower() in ("", "null", "none") else v
    return v
