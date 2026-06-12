from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from moltbook_client import MoltbookClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = PROJECT_ROOT / "runs"


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def safe_agent_name(profile_id: str, condition: str, run_short: str) -> str:
    return f"oc_{profile_id}_{condition.lower()}_{run_short}".lower()[:32]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def interaction_rows(
    *,
    run_id: str,
    profile_id: str,
    condition: str,
    agent_name: str,
    submolt_name: str,
    generated: dict,
    model_name: str,
    prompt_version: str,
    posted_post: dict | None = None,
    posted_comments: list[dict] | None = None,
) -> list[dict]:
    post_id = (posted_post or {}).get("id") or f"{profile_id}_{condition}_post"
    created_at = (posted_post or {}).get("created_at") or datetime.now(timezone.utc).isoformat()
    rows = [{
        "run_id": run_id,
        "profile_id": profile_id,
        "condition": condition,
        "agent_name": agent_name,
        "submolt": submolt_name,
        "kind": "post",
        "item_id": post_id,
        "post_id": post_id,
        "parent_id": None,
        "topic": generated.get("topic"),
        "title": generated["title"],
        "text": generated["post"],
        "model": model_name,
        "prompt_version": prompt_version,
        "substrate_access_policy": "full" if condition == "C" else "profile_only",
        "created_at": created_at,
        "generation_notes": generated.get("generation_notes"),
    }]
    posted_comments = posted_comments or []
    for index, comment_text in enumerate(generated.get("comments", [])):
        comment = posted_comments[index] if index < len(posted_comments) else {}
        rows.append({
            "run_id": run_id,
            "profile_id": profile_id,
            "condition": condition,
            "agent_name": agent_name,
            "submolt": submolt_name,
            "kind": "comment",
            "item_id": comment.get("id") or f"{post_id}_comment_{index}",
            "post_id": post_id,
            "parent_id": None,
            "topic": generated.get("topic"),
            "title": "",
            "text": comment_text,
            "model": model_name,
            "prompt_version": prompt_version,
            "substrate_access_policy": "full" if condition == "C" else "profile_only",
            "created_at": comment.get("created_at") or datetime.now(timezone.utc).isoformat(),
            "generation_notes": generated.get("generation_notes"),
        })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_run_dir", type=Path, help="Run directory created by prepare_openclaw_tasks.py")
    parser.add_argument("--base-url", default="http://localhost:4000/api/v1")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--no-post", action="store_true",
                        help="Do not post outputs again; export raw_interactions.jsonl directly from output.json files.")
    args = parser.parse_args()

    task_manifest_path = args.task_run_dir / "openclaw_task_manifest.json"
    if not task_manifest_path.exists():
        raise FileNotFoundError(task_manifest_path)
    task_manifest = json.loads(task_manifest_path.read_text(encoding="utf-8"))
    prompt_version = task_manifest.get("prompt_version", "openclaw-task-v0")
    generation_summary_path = args.task_run_dir / "openclaw_generation_summary.json"
    if not generation_summary_path.exists():
        generation_summary_path = args.task_run_dir / "openai_generation_summary.json"
    generation_summary = json.loads(generation_summary_path.read_text(encoding="utf-8")) if generation_summary_path.exists() else {}
    model_name = generation_summary.get("model", "openclaw-or-llm-generated")

    run_id = args.run_id or f"generated_{now_stamp()}"
    run_short = run_id.replace("generated_", "").replace("T", "").replace("Z", "")[-6:].lower()
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    submolt_name = f"gen{run_short}".lower()[:24]
    client = None
    submolt = {"name": submolt_name, "offline": True}
    credentials = []
    if not args.no_post:
        client = MoltbookClient(base_url=args.base_url)
        client.health()
        admin = client.register_agent(f"admin_{run_short}", f"Generated-output admin for {run_id}")
        submolt = client.create_submolt(admin["api_key"], submolt_name, f"Generated {run_short}", f"Generated OpenClaw outputs for {run_id}")
        credentials.append({"role": "admin", "agent_name": f"admin_{run_short}", "api_key": admin["api_key"]})

    interactions = []
    missing_outputs = []

    for task in task_manifest["tasks"]:
        output_path = Path(task["expected_output"])
        if not output_path.exists():
            missing_outputs.append(str(output_path))
            continue
        generated = json.loads(output_path.read_text(encoding="utf-8"))
        profile_id = task["profile_id"]
        condition = task["condition"]
        agent_name = safe_agent_name(profile_id, condition, run_short)
        posted_post = None
        posted_comments = []
        if client is not None:
            agent = client.register_agent(agent_name, f"Generated output agent for {profile_id} condition {condition}")
            credentials.append({
                "role": "condition_agent",
                "profile_id": profile_id,
                "condition": condition,
                "agent_name": agent_name,
                "api_key": agent["api_key"],
            })
            posted_post = client.create_post(agent["api_key"], submolt_name, generated["title"], generated["post"])
            for comment_text in generated.get("comments", []):
                posted_comments.append(client.create_comment(agent["api_key"], posted_post["id"], comment_text))
        interactions.extend(interaction_rows(
            run_id=run_id,
            profile_id=profile_id,
            condition=condition,
            agent_name=agent_name,
            submolt_name=submolt_name,
            generated=generated,
            model_name=model_name,
            prompt_version=prompt_version,
            posted_post=posted_post,
            posted_comments=posted_comments,
        ))

    manifest = {
        "run_id": run_id,
        "source_task_run": str(args.task_run_dir),
        "base_url": args.base_url,
        "posted_to_moltbook": not args.no_post,
        "submolt": submolt,
        "interaction_count": len(interactions),
        "missing_outputs": missing_outputs,
    }
    (run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if credentials:
        (run_dir / "agent_credentials.local.json").write_text(json.dumps(credentials, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(run_dir / "raw_interactions.jsonl", interactions)
    print(json.dumps({
        "run_id": run_id,
        "run_dir": str(run_dir),
        "posted_to_moltbook": not args.no_post,
        "interactions": len(interactions),
        "missing_outputs": len(missing_outputs),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
