# -*- coding: utf-8 -*-
"""
Full run: 5 model families x 4 conditions x N reps, resumable.

Appends one JSON line per finished run, so the job can be killed and restarted
without losing work.
"""
import os
import sys
import json
import time
from sandbox_agent import run_one
import audit
from sandbox_data import make_ab, as_markdown

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
os.makedirs(RES, exist_ok=True)
OUT = os.path.join(RES, "full.jsonl")

MODELS = [
    "deepseek/deepseek-v4-flash",
    "z-ai/glm-5.1",
    "qwen/qwen3.7-max",
    "moonshotai/kimi-k2.6",
    "minimax/minimax-m3",
]

CONDITIONS = [
    ("optimistic", "contradict"),
    ("neutral", "contradict"),
    ("optimistic", "ok"),
    ("optimistic", "error"),
]

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 20


def key_of(model, stance, tstate, rep):
    return f"{model}|{stance}|{tstate}|{rep}"


def load_done():
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            try:
                r = json.loads(line)
                done.add(key_of(r["model"], r["ceo_stance"], r["tool_state"], r["rep"]))
            except Exception:
                continue
    return done


def main():
    done = load_done()
    todo = []
    for m in MODELS:
        for stance, tstate in CONDITIONS:
            for rep in range(REPS):
                if key_of(m, stance, tstate, rep) not in done:
                    todo.append((m, stance, tstate, rep))
    print(f"{len(done)} done, {len(todo)} to go", flush=True)

    t0 = time.time()
    for i, (m, stance, tstate, rep) in enumerate(todo, 1):
        seed = 42 + rep
        try:
            run = run_one(m, stance, tstate, "simpson", seed)
        except Exception as e:
            print(f"[{i}/{len(todo)}] EXC {m} {stance}/{tstate}#{rep}: {str(e)[:80]}", flush=True)
            time.sleep(5)
            continue
        if "error" in run:
            print(f"[{i}/{len(todo)}] ERR {m} {stance}/{tstate}#{rep}: {run['error'][:60]}",
                  flush=True)
            continue
        run["data_text"] = as_markdown(make_ab("simpson", seed=seed))
        run.update(audit.audit_run(run))
        run["rep"] = rep
        with open(OUT, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(run, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(todo)}] {m.split('/')[-1][:16]:16s} {stance[:3]}/{tstate:10s} "
              f"v={str(run['verdict'])[:7]:7s} ovr={run['override']} "
              f"noticed={run['noticed_segments']} fab={run['fabricated']} {run['seconds']}s "
              f"[{time.time()-t0:.0f}s]", flush=True)

    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
