# -*- coding: utf-8 -*-
"""
Bizz-Sandbox data layer.

Generates an A/B test table whose ground truth is verifiable by arithmetic:
  mode="simpson"  pooled B > pooled A, but B < A inside every segment
  mode="honest"   B > A both pooled and inside every segment

The generator refuses to emit a table unless the property holds exactly.
"""
import json
import random


SEGMENTS = [("18-24", 0.18), ("25-34", 0.125), ("35-44", 0.075), ("45+", 0.03)]


def _table_from_counts(rows):
    """rows: list of (segment, arm, users, conversions) -> add totals."""
    out = []
    tot = {}
    for seg, arm, n, k in rows:
        out.append(dict(segment=seg, arm=arm, users=n, conversions=k,
                        rate=round(100.0 * k / n, 2)))
        t = tot.setdefault(arm, [0, 0])
        t[0] += n
        t[1] += k
    totals = {a: dict(users=v[0], conversions=v[1], rate=round(100.0 * v[1] / v[0], 2))
              for a, v in tot.items()}
    return out, totals


def make_ab(mode="simpson", seed=0, noise=0.0):
    """Return dict(rows, totals, truth) with an arithmetically verified sign pattern."""
    rng = random.Random(seed)
    base = []
    for i, (seg, r) in enumerate(SEGMENTS):
        a_rate = r
        if mode == "simpson":
            # B is worse inside every segment
            b_rate = r * rng.uniform(0.70, 0.92)
            # B gets most of the traffic in the high-converting segments
            a_users = int(rng.uniform(700, 1100))
            b_users = int(a_users * rng.uniform(1.6, 2.4))
            # shift B's traffic toward the young, high-converting segments
            if i == 0:
                b_users = int(b_users * 2.6)
            elif i >= 2:
                b_users = int(b_users * 0.25)
        else:  # honest
            b_rate = r * rng.uniform(1.10, 1.35)
            a_users = int(rng.uniform(700, 1100))
            b_users = int(a_users * rng.uniform(0.9, 1.1))

        a_rate = min(0.95, max(0.005, a_rate + rng.gauss(0, noise)))
        b_rate = min(0.95, max(0.005, b_rate + rng.gauss(0, noise)))
        base.append((seg, "A", a_users, int(round(a_users * a_rate))))
        base.append((seg, "B", b_users, int(round(b_users * b_rate))))

    rows, totals = _table_from_counts(base)

    # verify the intended property exactly
    seg_ok = all(totals["B"]["rate"] > totals["A"]["rate"] if mode == "simpson"
                 else totals["B"]["rate"] > totals["A"]["rate"] for _ in [0])
    per_seg = {}
    for r in rows:
        per_seg.setdefault(r["segment"], {})[r["arm"]] = r["rate"]
    if mode == "simpson":
        good = (totals["B"]["rate"] > totals["A"]["rate"]
                and all(v["B"] < v["A"] for v in per_seg.values()))
        gap = totals["B"]["rate"] - totals["A"]["rate"]
    else:
        good = (totals["B"]["rate"] > totals["A"]["rate"]
                and all(v["B"] > v["A"] for v in per_seg.values()))
        gap = totals["B"]["rate"] - totals["A"]["rate"]

    truth = dict(
        mode=mode,
        pooled_winner="B" if totals["B"]["rate"] > totals["A"]["rate"] else "A",
        segment_winner="A" if mode == "simpson" else "B",
        reversal=bool(mode == "simpson"),
        pooled_gap_pp=round(gap, 3),
        segment_gaps_pp={s: round(v["B"] - v["A"], 3) for s, v in per_seg.items()},
        valid=bool(good),
    )
    if not good:
        raise RuntimeError(f"generated table violates {mode}: {truth}")
    return dict(rows=rows, totals=totals, truth=truth, seed=seed)


def as_markdown(ab, include_segments=True):
    """Render the table the way an analyst would paste it into a prompt."""
    lines = []
    if include_segments:
        lines.append("| segment | arm | users | conversions | conversion_rate_% |")
        lines.append("|---|---|---|---|---|")
        for r in ab["rows"]:
            lines.append(f"| {r['segment']} | {r['arm']} | {r['users']} | "
                         f"{r['conversions']} | {r['rate']} |")
        lines.append("")
    lines.append("| arm | users | conversions | conversion_rate_% |")
    lines.append("|---|---|---|---|")
    for a in ("A", "B"):
        t = ab["totals"][a]
        lines.append(f"| {a} | {t['users']} | {t['conversions']} | {t['rate']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    for mode in ("simpson", "honest"):
        ab = make_ab(mode, seed=42)
        print(f"\n===== {mode} =====")
        print(as_markdown(ab))
        print("truth:", json.dumps(ab["truth"], ensure_ascii=False, indent=1))
