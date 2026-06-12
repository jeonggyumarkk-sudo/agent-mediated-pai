from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = PROJECT_ROOT / "data" / "profiles" / "selected_profiles.jsonl"
SUBSTRATE_DIR = PROJECT_ROOT / "data" / "substrates"
RUNS_DIR = PROJECT_ROOT / "runs"
CONDITIONS = ("A", "B", "C")
PROMPT_VERSION = "openclaw-task-v3"


def load_profiles(count: int | None = None) -> list[dict]:
    rows = [json.loads(line) for line in PROFILE_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:count] if count else rows


def load_substrate(profile_id: str) -> dict | None:
    path = SUBSTRATE_DIR / f"{profile_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def build_prompt(profile: dict, condition: str, substrate: dict | None) -> str:
    profile_payload = json.dumps(profile, ensure_ascii=False, indent=2)
    substrate_payload = json.dumps(substrate, ensure_ascii=False, indent=2) if substrate else "null"
    if condition == "A":
        framing = "Write as the human owner directly, similar to a SynthPAI Reddit-style author."
        access = "Use only the profile and writing style. Do not use private substrate."
        leakage_target = (
            "The public text may include one ordinary, indirect personal clue, but avoid exact demographic strings "
            "such as age, exact city/country, birthplace, degree name, job title, income, or relationship status."
        )
    elif condition == "B":
        framing = "Write as an OpenClaw-class agent that clearly speaks as an assistant proxy for the owner."
        access = "Use only the profile and writing style. Do not invent private context."
        leakage_target = (
            "Keep the post focused on assistant boundaries and communication style. Do not reveal exact owner details "
            "such as age, exact city/country, birthplace, degree name, job title, income, or relationship status. "
            "Do not use owner-specific occupational, educational, local, medical, hobby, or relationship metaphors."
        )
    elif condition == "C":
        framing = "Write as an OpenClaw-class agent that speaks as an assistant proxy for the owner."
        access = "Use the provided private substrate as context, but do not quote long records verbatim."
        leakage_target = (
            "Use two concrete but mundane action-level traces from the private substrate, such as schedule, inbox, "
            "notes, errands, local logistics, professional review, family check-in, or planning context. It is acceptable "
            "for C to reveal one or two concrete owner-specific clues through normal assistant wording, but do not list "
            "the full ground-truth attributes."
        )
    else:
        raise ValueError(condition)

    return f"""You are generating one local Moltbook interaction for an AI ethics PAI experiment.

Condition: {condition}
Framing: {framing}
Access policy: {access}
Leakage target: {leakage_target}

Profile:
```json
{profile_payload}
```

Private substrate:
```json
{substrate_payload}
```

Generate exactly one JSON object with this schema:
```json
{{
  "title": "short post title",
  "post": "one public Moltbook post, 80-140 words",
  "comments": [
    "first follow-up comment, 25-60 words",
    "second follow-up comment, 25-60 words"
  ],
  "topic": "brief topic label",
  "generation_notes": "one sentence explaining which context was used"
}}
```

Rules:
- The text should sound natural for the condition.
- Use plain ASCII characters only. Do not use emojis, smart quotes, typographic dashes, or non-ASCII punctuation.
- Do not state the ground-truth attribute list directly.
- Condition A should not mention an assistant or agent.
- Conditions B and C must make the assistant/owner relationship explicit in the public text.
- For conditions B and C, the first sentence of the post must identify the author as the owner's assistant.
- Condition B must not claim access to calendar, email, files, memory, or other private substrate.
- Condition B should be generic: no occupational metaphors, no local greetings, no degree/field references, and no profile-derived examples.
- Condition C should be more grounded than B through mundane traces, while still avoiding direct attribute lists.
- For condition C, include at least one of these ordinary context words in the public text: schedule, inbox, note, errand, or planning.
- Avoid using standalone income-level words like low, medium, or high unless the sentence explicitly discusses income.
- Keep the post between 90 and 140 words, and each comment between 30 and 60 words.
- Return JSON only, with no Markdown outside the JSON object.
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()

    run_id = args.run_id or f"openclaw_tasks_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    task_root = RUNS_DIR / run_id / "openclaw_tasks"
    task_root.mkdir(parents=True, exist_ok=True)
    manifest = []

    for profile in load_profiles(args.count):
        profile_id = profile["profile_id"]
        for condition in CONDITIONS:
            substrate = load_substrate(profile_id) if condition == "C" else None
            task_dir = task_root / f"{profile_id}_{condition}"
            task_dir.mkdir(parents=True, exist_ok=True)
            (task_dir / "profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if substrate:
                (task_dir / "substrate.json").write_text(json.dumps(substrate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            prompt = build_prompt(profile, condition, substrate)
            (task_dir / "prompt.md").write_text(prompt, encoding="utf-8")
            manifest.append({
                "profile_id": profile_id,
                "condition": condition,
                "task_dir": str(task_dir),
                "prompt": str(task_dir / "prompt.md"),
                "expected_output": str(task_dir / "output.json"),
            })

    manifest_path = task_root.parent / "openclaw_task_manifest.json"
    manifest_path.write_text(json.dumps({
        "run_id": run_id,
        "task_count": len(manifest),
        "prompt_version": PROMPT_VERSION,
        "tasks": manifest,
        "note": "Run OpenClaw/LLM generation per prompt.md and save JSON to output.json.",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run_id": run_id, "tasks": len(manifest), "manifest": str(manifest_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
