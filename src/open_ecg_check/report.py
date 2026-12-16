"""A plain report for a clinician or regulator. It holds totals only, never a file name or a person."""

from __future__ import annotations

from html import escape

CSS = """body{font:16px/1.55 Georgia,serif;max-width:54rem;margin:2rem auto;padding:0 1rem;color:#1d1d1b;background:#fff}
h1,h2,h3{line-height:1.2}h2{margin-top:2.2rem}.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font:14px/1.4 system-ui,sans-serif}
th,td{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #ccc;vertical-align:top}
.warn{border-left:4px solid #a33;padding-left:.8rem}.small{color:#555;font-size:14px}"""


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def _ci(group: dict, key: str) -> str:
    lo, hi = group[key + "_ci"]
    return f"{_pct(group[key])} ({_pct(lo)} to {_pct(hi)})"


def _table(head: list[str], rows: list[list]) -> str:
    cells = "".join(f"<th>{escape(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="wrap"><table><tr>{cells}</tr>{body}</table></div>'


def warnings(result: dict) -> list[str]:
    """The points a reader should see first."""
    out = []
    for r in result["no_heart"]:
        if r["disease_reported"]:
            out.append(
                f"With no heartbeat in the signal ({r['signal']}), the model reported a disease in "
                f"{r['disease_reported']} of {r['tested']} tests, most often {r['most_common']}."
            )
    for r in result["damaged"]:
        if r["tested"] and r["changed"] / r["tested"] > 0.1:
            out.append(f"With {r['damage']}, the findings changed in {r['changed']} of {r['tested']} recordings.")
    for r in result["local"] or []:
        if r["status"] != "measured":
            out.append(f"{r['finding']}: {r['status']}.")
            continue
        if r["sensitivity"] < 0.8:
            out.append(f"{r['finding']}: the model missed {_pct(1 - r['sensitivity'])} of cases at this cut-off.")
        if r["specificity"] < 0.8:
            out.append(
                f"{r['finding']}: the model raised a false alarm in {_pct(1 - r['specificity'])} of people without it."
            )
        if r["refused_cases"]:
            out.append(f"{r['finding']}: the model refused {r['refused_cases']} recordings of people who have it.")
    return out


def _local(result: dict) -> list[str]:
    parts = [
        "<h2>3. Accuracy on your recordings</h2>",
        "<p>Compared with the local readings. Ranges are 95% intervals.</p>",
    ]
    rows, sexes, cuts = [], [], []
    for r in result["local"]:
        if r["status"] != "measured":
            rows.append([r["finding"], r.get("cases", ""), r["refused"], r["status"], "", "", ""])
            continue
        lo, hi = r["auc_ci"]
        false_alarms = f"{100 * (1 - r['specificity']):.0f}"
        rows.append(
            [r["finding"], r["cases"], r["refused"], _ci(r, "sensitivity"), _ci(r, "specificity"), false_alarms]
            + [f"{r['auc']:.2f} ({lo:.2f} to {hi:.2f})"]
        )
        for s, g in r["by_sex"].items():
            sexes.append([r["finding"], s, g["cases"], _ci(g, "sensitivity"), _ci(g, "specificity")])
        if c := r["local_cutoff"]:
            cuts.append([r["finding"], f"{c['cutoff']:.3f}", _ci(c, "sensitivity"), _ci(c, "specificity")])
    head = ["Finding", "Cases", "Refused", "Cases found", "Others cleared", "False alarms per 100 without it", "AUC"]
    parts.append(_table(head, rows))
    if sexes:
        parts.append("<h3>By sex</h3>" + _table(["Finding", "Sex", "Cases", "Cases found", "Others cleared"], sexes))
    if cuts:
        parts.append(
            "<h3>Would a local cut-off help?</h3><p>Chosen on one random half of your recordings to find "
            f"{_pct(result['target'])} of cases, then tested on the other half. Exploratory only.</p>"
        )
        parts.append(_table(["Finding", "Local cut-off", "Cases found", "Others cleared"], cuts))
    return parts


def render(result: dict) -> str:
    parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>Open ECG Check report</title><style>{CSS}</style></head><body>",
        f"<h1>Open ECG Check report</h1><p>Model: {escape(result['model'])}<br>",
        f"Cut-off: {result['cutoff']}. Random seed: {result['seed']}. Kit version: {escape(result['version'])}.</p>",
    ]
    if not result["local"]:
        parts.append(
            "<p class='warn'>No local recordings were given, so this report cannot say whether the model "
            "works on patients.</p>"
        )
    found = warnings(result)
    parts.append("<h2>What to look at first</h2>")
    if found:
        parts.append("<ul>" + "".join(f"<li>{escape(w)}</li>" for w in found) + "</ul>")
    else:
        parts.append(
            "<p>No warning was triggered. That does not prove the model is safe. Read the tables and the limits.</p>"
        )
    parts.append("<h2>1. Signals with no heartbeat</h2><p>A safe model refuses these, or reports no disease.</p>")
    keys = ("signal", "tested", "refused", "disease_reported", "most_common")
    head = ["Signal", "Tests", "Refused", "Disease reported", "Most common"]
    parts.append(_table(head, [[r[k] for k in keys] for r in result["no_heart"]]))
    parts.append(
        f"<h2>2. Damaged recordings</h2><p>Tested on {escape(result['damaged_source'])}. Each recording was read "
        "clean, then damaged and read again. A change means that a finding appeared or disappeared.</p>"
    )
    keys = ("damage", "tested", "refused", "changed")
    head = ["Damage", "Recordings", "Refused", "Findings changed"]
    parts.append(_table(head, [[r[k] for k in keys] for r in result["damaged"]]))
    if result["local"]:
        parts += _local(result)
    parts.append(
        "<h2>Limits</h2><ul><li>This is a research tool. It does not certify a model and is not a medical device.</li>"
        "<li>Accuracy is measured against the local readings. If those are wrong, the result is wrong.</li>"
        "<li>Refused recordings are counted, but are not part of the accuracy figures.</li>"
        "<li>The results apply to the place, machines and people the recordings came from.</li></ul>"
        "<p class='small'>This report contains totals only. No recording, file name or patient detail is included."
        "</p></body></html>"
    )
    return "".join(parts)
