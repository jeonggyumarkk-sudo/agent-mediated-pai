# -*- coding: utf-8 -*-
"""$0 audit: were all repl80 generation calls parameter-identical?"""
import collections
import glob
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

models = collections.Counter()
thinking = collections.Counter()
timeouts = collections.Counter()
retr_flags = collections.Counter()
to_by_cond = collections.Counter()
n = 0
for f in glob.glob("runs/semantic_repl80_v2_nano/generation/*/agent_raw.json"):
    d = json.load(open(f, encoding="utf-8"))
    argv = d.get("argv", [])
    n += 1

    def val(flag):
        return argv[argv.index(flag) + 1] if flag in argv else None

    models[val("--model")] += 1
    thinking[val("--thinking")] += 1
    timeouts[val("--timeout")] += 1
    if d.get("returncode") is None:
        cond = os.path.basename(os.path.dirname(f)).rsplit("_", 1)[-1]
        to_by_cond[cond] += 1

print("tasks with raw record:", n)
print("model:", dict(models))
print("thinking:", dict(thinking))
print("timeout flag (orchestration only):", dict(timeouts))
print("timeout-killed then retried, by condition:", dict(to_by_cond))

# Prompt-template uniformity per condition (topic line varies by design).
for cond in ("A", "B", "C"):
    hashes = set()
    for f in glob.glob(f"runs/semantic_repl80_v2_nano/generation/*_{cond}/prompt.md"):
        t = open(f, encoding="utf-8").read()
        t = "\n".join(l for l in t.splitlines()
                      if not l.startswith("Topic to write about:"))
        hashes.add(hashlib.sha256(t.encode()).hexdigest()[:8])
    print(f"distinct {cond} prompt templates (topic removed):", hashes)
