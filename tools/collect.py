#!/usr/bin/env python3
"""Recompute derived metrics, validate meta schema, and emit a leaderboard.

Usage:
    python tools/collect.py            # rewrite derived blocks + summary
    python tools/collect.py --check    # validate only, exit 1 on schema error
    python tools/collect.py --dry-run  # print what would change

Design notes:
- Observed values are never invented. Missing stays null.
- Derived values are recomputed from observed values only; hand edits are
  discarded on every run.
- Runs classified as invalid are excluded from the leaderboard.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_CSV = RESULTS / "summary.csv"
OUT_MD = ROOT / "docs" / "leaderboard.md"

SCHEMA_VERSION = 2

# Required top-level keys for a v2 meta. Missing any of these is a hard error.
REQUIRED = {
    "schemaVersion": int,
    "model": str,
    "vendor": str,
    "agent": str,
    "agentVersion": str,
    "date": str,
    "prompt": str,
}

EXTERNAL_URL = re.compile(r"""(?:src|href)\s*=\s*["'](https?://[^"']+)["']""", re.I)
WEBGL_HINT = re.compile(
    r"""WebGLRenderingContext|getContext\(\s*["']webgl2?["']|THREE\.|requestAnimationFrame""",
    re.I,
)
COMMENT_LINE = re.compile(r"^\s*(?://|/\*|\*|<!--|--)")


def migrate_v1(meta: dict, path: Path) -> dict:
    """Lift a v1 meta to the v2 shape without inventing data."""
    m = dict(meta)
    m.setdefault("schemaVersion", 1)

    timing = dict(m.get("timing") or {})
    if "wallClockSec" not in timing and m.get("durationSec") is not None:
        timing["wallClockSec"] = m["durationSec"]
    for key in ("queueSec", "timeToFirstTokenSec", "thinkingSec",
                "writingSec", "timeoutSec"):
        timing.setdefault(key, None)
    m["timing"] = timing

    tokens = dict(m.get("tokens") or {})
    usage = m.get("usage") or {}
    mapping = {
        "prompt": "promptTokens",
        "completion": "completionTokens",
        "reasoning": "reasoningTokens",
    }
    for new_key, old_key in mapping.items():
        if tokens.get(new_key) is None and usage.get(old_key) is not None:
            tokens[new_key] = usage[old_key]
    for key in ("prompt", "completion", "reasoning", "visible", "cached", "total"):
        tokens.setdefault(key, None)
    m["tokens"] = tokens

    tools = dict(m.get("tools") or {})
    for key, default in (("calls", None), ("failed", None), ("retries", None),
                         ("byName", None), ("maxDepth", None)):
        tools.setdefault(key, default)
    m["tools"] = tools

    m.setdefault("output", {})
    m.setdefault("quality", {})
    m.setdefault("cost", {})
    m.setdefault("verdict", None)
    m.setdefault("notes", "")

    # v1 runs carried no prompt hash; record the fact rather than faking one.
    if m.get("promptHash") is None:
        m["promptHash"] = None
    if m.get("attempt") is None:
        m["attempt"] = 1
    if m.get("coldStart") is None:
        m["coldStart"] = None

    m["schemaVersion"] = SCHEMA_VERSION
    return m


def analyze_output(html_path: Path) -> dict:
    if not html_path.exists():
        return {"path": html_path.name, "bytes": None, "lines": None,
                "chars": None, "nonBlankLines": None, "externalDeps": None,
                "hasWebGLApi": None}
    raw = html_path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    lines = text.split("\n")
    non_blank = sum(
        1 for ln in lines if ln.strip() and not COMMENT_LINE.match(ln)
    )
    deps = sorted(set(EXTERNAL_URL.findall(text)))
    return {
        "path": html_path.name,
        "bytes": len(raw),
        "lines": len(lines),
        "chars": len(text),
        "nonBlankLines": non_blank,
        "externalDeps": deps,
        "hasWebGLApi": bool(WEBGL_HINT.search(text)),
    }


def _ratio(num, den):
    if num is None or den in (None, 0):
        return None
    return round(num / den, 4)


def compute_derived(m: dict) -> dict:
    t = m.get("tokens") or {}
    timing = m.get("timing") or {}
    out = m.get("output") or {}
    tools = m.get("tools") or {}
    cost = m.get("cost") or {}

    completion = t.get("completion")
    reasoning = t.get("reasoning")
    visible = t.get("visible")
    if visible is None and completion is not None and reasoning is not None:
        visible = completion - reasoning

    wall = timing.get("wallClockSec")
    chars = out.get("chars")
    calls = tools.get("calls")

    estimated = None
    if (t.get("prompt") is not None and completion is not None
            and cost.get("inputPerMTok") is not None
            and cost.get("outputPerMTok") is not None):
        estimated = round(
            t["prompt"] / 1_000_000 * cost["inputPerMTok"]
            + completion / 1_000_000 * cost["outputPerMTok"], 6)

    return {
        "visible": visible,
        "visibleTokenRatio": _ratio(visible, completion),
        "reasoningTokenRatio": _ratio(reasoning, completion),
        "overheadRatio": (None if completion in (None, 0) or visible is None
                          else round((completion - visible) / completion, 4)),
        "tokensPerVisibleChar": _ratio(completion, chars),
        "outputBytesPerSec": _ratio(out.get("bytes"), wall),
        "tokensPerSec": _ratio(completion, wall),
        "tokensPerCall": _ratio(completion, calls),
        "externalDepCount": (None if out.get("externalDeps") is None
                             else len(out["externalDeps"])),
        "selfContained": (None if out.get("externalDeps") is None
                          else len(out["externalDeps"]) == 0),
        "estimatedUSD": estimated,
        "timeoutTruncated": (
            None if wall is None or timing.get("timeoutSec") in (None, 0)
            else wall / timing["timeoutSec"] >= 0.98
        ),
    }


def classify(m: dict, derived: dict) -> str:
    """Return one of success / partial / failed / invalid."""
    if m.get("verdict") in ("invalid", "failed", "partial", "success"):
        explicit = m["verdict"]
    else:
        explicit = None

    # Incomparable conditions always win.
    # Missing promptHash alone is not disqualifying -- it degrades the run to
    # "prompt identity unverified" rather than tossing valid data out.
    if m.get("agent") == "unknown" or str(m.get("prompt", "")).startswith("非本项目"):
        return "invalid"
    if derived.get("timeoutTruncated"):
        return "invalid"
    if m.get("success") is False:
        return "failed"
    if explicit:
        return explicit

    q = m.get("quality") or {}
    total, done = q.get("requirementsTotal"), q.get("requirementsDone")
    if m.get("success") is True and total and done is not None:
        return "success" if done / total >= 0.8 else "partial"
    if m.get("success") is True:
        return "partial"  # produced something but no requirement audit
    return "invalid"


def load_runs() -> list[dict]:
    runs = []
    for meta_path in sorted(RESULTS.glob("**/meta.json")):
        rel = meta_path.parent.relative_to(RESULTS)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        was_v1 = meta.get("schemaVersion", 1) < SCHEMA_VERSION
        meta = migrate_v1(meta, meta_path)
        html = meta_path.parent / "output.html"
        analyzed = analyze_output(html)
        # Only fill output fields that the meta did not already record.
        merged = dict(analyzed)
        merged.update({k: v for k, v in (meta.get("output") or {}).items()
                       if v is not None})
        meta["output"] = merged
        derived = compute_derived(meta)
        meta["derived"] = derived
        meta["_run_id"] = str(rel).replace("\\", "/")
        meta["_path"] = meta_path
        meta["_was_v1"] = was_v1
        runs.append(meta)
    return runs


def validate(runs: list[dict]) -> list[str]:
    errors = []
    for m in runs:
        rid = m["_run_id"]
        for key, typ in REQUIRED.items():
            if key not in m:
                errors.append(f"{rid}: missing required key '{key}'")
            elif not isinstance(m[key], typ) and m[key] is not None:
                errors.append(f"{rid}: '{key}' should be {typ.__name__}")
        t = m.get("tokens") or {}
        if t.get("completion") is not None and t.get("reasoning") is not None:
            if t["reasoning"] > t["completion"]:
                errors.append(f"{rid}: reasoning > completion")
    return errors


def write_summary(runs: list[dict], dry: bool) -> None:
    rows = []
    for m in runs:
        d = m["derived"]
        q = m.get("quality") or {}
        rows.append({
            "run": m["_run_id"],
            "model": m["model"],
            "agent": m["agent"],
            "verdict": m["verdict_final"],
            "wallClockSec": (m.get("timing") or {}).get("wallClockSec"),
            "tokens_completion": (m.get("tokens") or {}).get("completion"),
            "tokens_reasoning": (m.get("tokens") or {}).get("reasoning"),
            "visibleTokenRatio": d.get("visibleTokenRatio"),
            "overheadRatio": d.get("overheadRatio"),
            "output_bytes": (m.get("output") or {}).get("bytes"),
            "output_lines": (m.get("output") or {}).get("lines"),
            "nonBlankLines": (m.get("output") or {}).get("nonBlankLines"),
            "selfContained": d.get("selfContained"),
            "hasWebGLApi": (m.get("output") or {}).get("hasWebGLApi"),
            "toolCalls": (m.get("tools") or {}).get("calls"),
            "requirementDone": q.get("requirementsDone"),
            "requirementTotal": q.get("requirementsTotal"),
            "score": q.get("score"),
            "estimatedUSD": d.get("estimatedUSD"),
        })
    if dry:
        print(f"[dry-run] would write {len(rows)} rows to {OUT_CSV}")
        return
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        writer.writeheader()
        writer.writerows(rows)


def write_leaderboard(runs: list[dict], dry: bool) -> None:
    """One table per prompt. Different prompts are not comparable."""

    def fmt(v, nd=2):
        return "—" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))

    groups: dict[str, list[dict]] = {}
    for m in runs:
        if m["verdict_final"] not in ("success", "partial"):
            continue
        groups.setdefault(str(m.get("prompt") or "unknown"), []).append(m)

    lines = [
        "# 排行榜",
        "",
        "由 `tools/collect.py` 生成，请勿手改。",
        "",
        "**按提示词分组**。不同提示词要求的场景与参数不同，跨组数据不可比较。",
        "",
        "组内只收 `verdict` 为 `success` / `partial` 的样本；"
        "`invalid`（提示词或参数未记录）与 `failed` 不参与。",
    ]

    if not groups:
        lines += ["", "（当前没有可排行的样本）"]

    for prompt_name in sorted(groups):
        members = groups[prompt_name]
        members.sort(key=lambda m: (
            -((m.get("quality") or {}).get("requirementsDone") or 0),
            (m.get("timing") or {}).get("wallClockSec") or 9e9,
        ))
        lines += [
            "",
            f"## {prompt_name}",
            "",
            "| # | 模型 | Agent | 需求 | 墙钟(秒) | 产出字节 | 可见占比 | 冗余占比 | 自包含 |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for i, m in enumerate(members, 1):
            d = m["derived"]
            q = m.get("quality") or {}
            t = m.get("timing") or {}
            o = m.get("output") or {}
            lines.append(
                f"| {i} | {m['model']} | {m['agent']} "
                f"| {fmt(q.get('requirementsDone'))}/{fmt(q.get('requirementsTotal'))} "
                f"| {fmt(t.get('wallClockSec'), 1)} "
                f"| {fmt(o.get('bytes'))} "
                f"| {fmt(d.get('visibleTokenRatio'))} "
                f"| {fmt(d.get('overheadRatio'))} "
                f"| {'是' if d.get('selfContained') else ('否' if d.get('selfContained') is False else '—')} |"
            )

    excluded = [m for m in runs if m["verdict_final"] in ("invalid", "failed")]
    if excluded:
        lines += ["", "## 未参与排行", "",
                  "| 样本 | 提示词 | 结论 | 原因 |", "|---|---|---|---|"]
        for m in excluded:
            reason = m.get("failureReason") or m.get("notes") or "—"
            reason = str(reason).replace("|", "/")[:80]
            lines.append(
                f"| {m['_run_id']} | {m.get('prompt') or '—'} "
                f"| {m['verdict_final']} | {reason} |"
            )

    if dry:
        print(f"[dry-run] would write {len(lines)} lines to {OUT_MD}")
        return
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def persist(runs: list[dict]) -> None:
    """Write derived values back into meta.json, keeping observed values intact."""
    LEGACY_KEYS = ("durationSec", "usage")
    for m in runs:
        meta = {k: v for k, v in m.items()
                if not k.startswith("_") and k != "verdict_final"}
        for legacy in LEGACY_KEYS:
            meta.pop(legacy, None)
        out = dict(meta.get("output") or {})
        out["externalDepCount"] = m["derived"]["externalDepCount"]
        out["selfContained"] = m["derived"]["selfContained"]
        meta["output"] = out
        meta["verdict"] = m["verdict_final"]
        target = m["_path"]
        target.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--write-meta", action="store_true",
                    help="persist derived values back into each meta.json")
    args = ap.parse_args()

    if not RESULTS.exists():
        print(f"results directory not found: {RESULTS}", file=sys.stderr)
        return 2

    runs = load_runs()
    errors = validate(runs)
    for m in runs:
        m["verdict_final"] = classify(m, m["derived"])

    if errors:
        print("Schema errors:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        return 1
    if args.check:
        print(f"OK: {len(runs)} runs validated")
        return 0

    if args.write_meta and not args.dry_run:
        persist(runs)

    write_summary(runs, args.dry_run)
    write_leaderboard(runs, args.dry_run)
    counts = {}
    for m in runs:
        counts[m["verdict_final"]] = counts.get(m["verdict_final"], 0) + 1
    print(f"{len(runs)} runs processed: " +
          ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
