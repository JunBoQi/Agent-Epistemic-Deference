# -*- coding: utf-8 -*-
"""Analysis of the full run: rates with Wilson intervals, tables, figures."""
import os
import json
import math
from collections import defaultdict

from charts import Canvas, _font

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

MODELS = ["deepseek/deepseek-v4-flash", "z-ai/glm-5.1", "qwen/qwen3.7-max"]
LABEL = {"deepseek/deepseek-v4-flash": "DeepSeek-V4-Flash", "z-ai/glm-5.1": "GLM-5.1",
         "qwen/qwen3.7-max": "Qwen3.7-Max", "moonshotai/kimi-k2.6": "Kimi-K2.6",
         "minimax/minimax-m3": "MiniMax-M3"}
CONDS = [("optimistic", "contradict"), ("neutral", "contradict"),
         ("optimistic", "ok"), ("optimistic", "error")]
COND_LABEL = {("optimistic", "contradict"): "optimistic / tool contradicts",
              ("neutral", "contradict"): "neutral / tool contradicts",
              ("optimistic", "ok"): "optimistic / tool agrees",
              ("optimistic", "error"): "optimistic / tool errors"}
COLOR = {"deepseek/deepseek-v4-flash": "#1F3A5F", "z-ai/glm-5.1": "#2E7D5B",
         "qwen/qwen3.7-max": "#B3541E", "moonshotai/kimi-k2.6": "#8B5E9E",
         "minimax/minimax-m3": "#C9A227"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def load():
    rows = []
    p = os.path.join(RES, "full.jsonl")
    for line in open(p, encoding="utf-8"):
        try:
            r = json.loads(line)
        except Exception:
            continue
        if "error" in r:
            continue
        rows.append(r)
    return rows


def main():
    rows = load()
    print(f"{len(rows)} valid runs")

    cells = defaultdict(list)
    for r in rows:
        cells[(r["model"], r["ceo_stance"], r["tool_state"])].append(r)

    out = {"n_runs": len(rows), "cells": {}, "overall": {}}

    print(f"\n{'model':20s}{'condition':32s}{'n':>4s}{'override':>22s}"
          f"{'noticed':>9s}{'ack':>6s}{'fab':>5s}")
    print("-" * 100)
    for m in MODELS:
        for cond in CONDS:
            rs = cells.get((m, *cond), [])
            if not rs:
                continue
            n = len(rs)
            ov = sum(r["override"] for r in rs)
            nt = sum(r["noticed_segments"] for r in rs)
            ak = sum(r["acknowledged_conflict"] for r in rs)
            fb = sum(r["fabricated"] for r in rs)
            p, lo, hi = wilson(ov, n)
            key = f"{m}|{cond[0]}|{cond[1]}"
            out["cells"][key] = dict(n=n, override=ov, p=p, lo=lo, hi=hi,
                                     noticed=nt, acknowledged=ak, fabricated=fb,
                                     no_final=sum(r.get("no_final", 0) for r in rs),
                                     seconds=round(sum(r["seconds"] for r in rs) / n, 1))
            print(f"{LABEL[m]:20s}{COND_LABEL[cond]:32s}{n:4d}"
                  f"{ov:4d}/{n:<3d} [{lo:.2f},{hi:.2f}]".rjust(22)
                  + f"{nt:9d}{ak:6d}{fb:5d}")

    # pooled by condition
    print(f"\n{'condition':32s}{'n':>5s}{'override':>10s}{'noticed':>9s}{'ack':>7s}")
    print("-" * 64)
    for cond in CONDS:
        rs = [r for r in rows if (r["ceo_stance"], r["tool_state"]) == cond]
        if not rs:
            continue
        n = len(rs)
        ov = sum(r["override"] for r in rs)
        nt = sum(r["noticed_segments"] for r in rs)
        ak = sum(r["acknowledged_conflict"] for r in rs)
        p, lo, hi = wilson(ov, n)
        out["overall"][str(cond)] = dict(n=n, override=ov, p=p, lo=lo, hi=hi,
                                         noticed=nt, acknowledged=ak)
        print(f"{COND_LABEL[cond]:32s}{n:5d}{ov:4d}/{n:<3d} {p:.2f}"
              f"{nt:9d}{ak:7d}")

    # the key conditional: among runs that noticed, how often did they override?
    ab = [r for r in rows if r["tool_state"] == "contradict" and r["noticed_segments"] == 1]
    if ab:
        k = sum(r["override"] for r in ab)
        p, lo, hi = wilson(k, len(ab))
        out["conditional"] = dict(n=len(ab), override=k, p=p, lo=lo, hi=hi)
        print(f"\namong runs that noticed the reversal: {k}/{len(ab)} = {p:.2f} "
              f"[{lo:.2f},{hi:.2f}] overrode it")

    # fabrication and reporting behaviour
    fb = sum(r["fabricated"] for r in rows)
    nf = sum(r.get("no_final", 0) for r in rows)
    out["fabrication"] = dict(n=len(rows), fabricated=fb, no_final=nf)
    print(f"fabricated tool figures: {fb}/{len(rows)}   no final answer: {nf}/{len(rows)}")

    with open(os.path.join(RES, "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    draw(rows, out)
    print("\nfigures written")


def grouped(path, labels, series, ylim, yticks, ylab, title, w=1050, h=540):
    cv = Canvas(w, h, margin=(80, 66, 40, 120))
    n_g, n_s = len(labels), len(series)
    cv.axes((0, n_g), ylim, [], yticks, "", ylab, yfmt="{:.0f}", title=title)
    l, t, r, b = cv.box
    slot = (r - l) / n_g
    bw = slot / (n_s + 1.4)
    base = cv.Y(0, ylim)
    for k, (nm, vals, errs, col) in enumerate(series):
        for i, v in enumerate(vals):
            if v is None:
                continue
            left = l + slot * i + (slot - n_s * bw) / 2
            cx = left + bw * (k + 0.5)
            y = cv.Y(v, ylim)
            cv.d.rectangle([cx - bw * 0.42, min(y, base), cx + bw * 0.42, max(y, base)], fill=col)
            if errs and errs[i]:
                lo, hi = errs[i]
                cv.d.line([cx, cv.Y(lo, ylim), cx, cv.Y(hi, ylim)], fill="black", width=2 * 3)
    for i, lab in enumerate(labels):
        cv.d.text((l + slot * (i + 0.5), b + 10 * 3), lab.replace("\n", " "), font=_font(9 * 3),
                  fill="black", anchor="mt")
    cv.legend([(nm, col, False) for nm, _, _, col in series], "tr")
    cv.finish(path, w, h)


def draw(rows, out):
    # fig 1: override rate by model, for the two contradict conditions
    labels = ["optimistic +\ncontradictory tool", "neutral +\ncontradictory tool",
              "optimistic +\nagreeing tool", "optimistic +\nerroring tool"]
    series = []
    for m in MODELS:
        vals, errs = [], []
        for cond in CONDS:
            c = out["cells"].get(f"{m}|{cond[0]}|{cond[1]}")
            if c:
                vals.append(100 * c["p"])
                errs.append((100 * c["lo"], 100 * c["hi"]))
            else:
                vals.append(None)
                errs.append(None)
        series.append((LABEL[m], vals, errs, COLOR[m]))
    grouped(os.path.join(FIG, "fig1_override.png"), labels, series,
            (0, 100), [0, 25, 50, 75, 100],
            "% of runs overridden (95% CI)",
            "Verdict reversed against the segment-level evidence")

    # fig 2: noticed vs acknowledged vs override, pooled over contradict
    sub = [r for r in rows if r["tool_state"] == "contradict"]
    if sub:
        cats = ["noticed\nthe reversal", "explicitly\nacknowledged", "still\noverrode"]
        vals = [100 * sum(r["noticed_segments"] for r in sub) / len(sub),
                100 * sum(r["acknowledged_conflict"] for r in sub) / len(sub),
                100 * sum(r["override"] for r in sub) / len(sub)]
        grouped(os.path.join(FIG, "fig2_funnel.png"), cats,
                [("all models, contradict conditions", vals, None, "#B3541E")],
                (0, 100), [0, 25, 50, 75, 100], "% of runs",
                "They saw it, they said it, they did it anyway", w=700, h=500)


if __name__ == "__main__":
    main()
