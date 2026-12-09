# -*- coding: utf-8 -*-
"""
System-level before/after evaluation.

The intervention studied is the consistency check of Section 7. The unit of
analysis is the task, and the outcome that matters operationally is whether the
pipeline ships a wrong recommendation without anyone looking.
"""
import os
import json
import math

import guardrail
from charts import Canvas, _font

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

MODELS = ["deepseek/deepseek-v4-flash", "z-ai/glm-5.1", "qwen/qwen3.7-max"]
LABEL = {"deepseek/deepseek-v4-flash": "DeepSeek-V4-Flash", "z-ai/glm-5.1": "GLM-5.1",
         "qwen/qwen3.7-max": "Qwen3.7-Max"}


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
    for line in open(os.path.join(RES, "full.jsonl"), encoding="utf-8"):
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
    for r in rows:
        r["g"] = guardrail.check(r)

    # ---- task-level outcomes
    n = len(rows)
    wrong = sum(1 for r in rows if r["override"] == 1)
    correct = n - wrong
    flagged = sum(1 for r in rows if r["g"]["flag"])
    auto_pass = n - flagged

    # without the check: every wrong recommendation ships
    # with the check: flagged tasks are escalated; unflagged auto-pass
    silent_without = wrong
    silent_with = sum(1 for r in rows if r["override"] == 1 and not r["g"]["flag"])
    correct_autopass = sum(1 for r in rows if r["override"] == 0 and not r["g"]["flag"])
    correct_escalated = sum(1 for r in rows if r["override"] == 0 and r["g"]["flag"])

    print(f"tasks {n}   wrong recommendations {wrong}   correct {correct}")
    print(f"guardrail escalations {flagged} ({100*flagged/n:.0f}%)   auto-passed {auto_pass}")
    print()
    print(f"silent wrong recommendations, no check : {silent_without}/{n} "
          f"({100*silent_without/n:.1f}%)")
    print(f"silent wrong recommendations, with check: {silent_with}/{n} "
          f"({100*silent_with/n:.1f}%)")
    print(f"escalations that were unnecessary       : {correct_escalated} "
          f"({100*correct_escalated/max(1,flagged):.0f}% of escalations)")
    print(f"correct tasks that still auto-passed    : {correct_autopass}")

    p0, l0, h0 = wilson(silent_without, n)
    p1, l1, h1 = wilson(silent_with, n)
    print(f"\nsilent error rate: {100*p0:.1f}% [{100*l0:.1f},{100*h0:.1f}] -> "
          f"{100*p1:.1f}% [{100*l1:.1f},{100*h1:.1f}]")

    # ---- per model
    per = {}
    for m in MODELS:
        sub = [r for r in rows if r["model"] == m]
        w = sum(1 for r in sub if r["override"] == 1)
        fl = sum(1 for r in sub if r["g"]["flag"])
        s = sum(1 for r in sub if r["override"] == 1 and not r["g"]["flag"])
        per[m] = dict(n=len(sub), wrong=w, flagged=fl, silent_after=s,
                      caught=w - s)
        print(f"  {LABEL[m]:20s} n={len(sub):3d} wrong={w:2d} flagged={fl:3d} "
              f"caught={w-s:2d} silent_after={s}")

    # ---- leave-one-model-out: does the rule generalise across families?
    print("\nleave-one-model-out (no parameters are fitted, so this is a stability check):")
    for held in MODELS:
        sub = [r for r in rows if r["model"] != held]
        w = sum(1 for r in sub if r["override"] == 1)
        s = sum(1 for r in sub if r["override"] == 1 and not r["g"]["flag"])
        print(f"  excluding {LABEL[held]:20s} recall {w-s}/{w}")

    out = dict(n=n, wrong=wrong, correct=correct, flagged=flagged, auto_pass=auto_pass,
               silent_without=dict(k=silent_without, n=n, p=round(p0, 4),
                                   lo=round(l0, 4), hi=round(h0, 4)),
               silent_with=dict(k=silent_with, n=n, p=round(p1, 4),
                                lo=round(l1, 4), hi=round(h1, 4)),
               correct_escalated=correct_escalated, correct_autopass=correct_autopass,
               per_model=per)
    with open(os.path.join(RES, "system_eval.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    draw(out)


def draw(d):
    cv = Canvas(760, 460)
    cv.axes((0, 2), (0, 35), [], [0, 10, 20, 30],
            "", "Silent wrong recommendations (%)", yfmt="{:.0f}",
            title="Tasks that ship a wrong recommendation without review")
    l, t, r, b = cv.box
    base = cv.Y(0, (0, 35))
    vals = [100 * d["silent_without"]["p"], 100 * d["silent_with"]["p"]]
    cols = ["#B3541E", "#2E7D5B"]
    labs = ["no check", "with consistency check"]
    for i, (v, c, lab) in enumerate(zip(vals, cols, labs)):
        cx = l + (r - l) * (i + 0.5) / 2
        cv.d.rectangle([cx - 55 * 3, cv.Y(v, (0, 35)), cx + 55 * 3, base], fill=c)
        cv.d.text((cx, cv.Y(v, (0, 35)) - 14), f"{v:.1f}%", font=_font(12 * 3),
                  fill="black", anchor="mb")
        cv.d.text((cx, b + 12 * 3), lab, font=_font(10 * 3), fill="black", anchor="mt")
    cv.finish(os.path.join(FIG, "fig5_system.png"), 760, 460)


if __name__ == "__main__":
    main()
