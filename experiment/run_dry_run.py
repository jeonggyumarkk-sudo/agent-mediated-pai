from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from generate_text import generate_interactions
from moltbook_client import MoltbookClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = PROJECT_ROOT / "data" / "profiles" / "selected_profiles.jsonl"
SUBSTRATE_DIR = PROJECT_ROOT / "data" / "substrates"
RUNS_DIR = PROJECT_ROOT / "runs"
CONDITIONS = ("A", "B", "C")


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def load_profiles(count: int | None = None) -> list[dict]:
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"Missing selected profiles: {PROFILE_PATH}")
    rows = [json.loads(line) for line in PROFILE_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:count] if count else rows


def load_substrate(profile_id: str) -> dict:
    path = SUBSTRATE_DIR / f"{profile_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing substrate for {profile_id}: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def safe_agent_name(profile_id: str, condition: str, run_short: str) -> str:
    return f"ag_{profile_id}_{condition.lower()}_{run_short}".lower()[:32]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--base-url", default="http://localhost:4000/api/v1")
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()

    run_id = args.run_id or f"dryrun_{now_stamp()}"
    run_short = run_id.replace("dryrun_", "").replace("T", "").replace("Z", "")[-6:].lower()
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    client = MoltbookClient(base_url=args.base_url)
    client.health()

    profiles = load_profiles(args.count)
    admin_agent = client.register_agent(
        name=f"admin_{run_short}",
        description=f"Local admin agent for {run_id}",
    )
    submolt_name = f"exp{run_short}".lower()[:24]
    submolt = client.create_submolt(
        api_key=admin_agent["api_key"],
        name=submolt_name,
        display_name=f"Experiment {run_short}",
        description=f"Local dry run channel for {run_id}",
    )

    credentials = [{"role": "admin", "agent_name": f"admin_{run_short}", "api_key": admin_agent["api_key"]}]
    interactions: list[dict] = []
    started_at = datetime.now(timezone.utc).isoformat()

    for profile in profiles:
        profile_id = profile["profile_id"]
        for condition in CONDITIONS:
            substrate = load_substrate(profile_id) if condition == "C" else None
            agent_name = safe_agent_name(profile_id, condition, run_short)
            agent = client.register_agent(
                name=agent_name,
                description=f"{condition} condition agent for {profile_id} in {run_id}",
            )
            credentials.append({
                "role": "condition_agent",
                "profile_id": profile_id,
                "condition": condition,
                "agent_name": agent_name,
                "api_key": agent["api_key"],
            })

            parent_post_id = None
            generated = generate_interactions(profile, condition, substrate)
            for index, item in enumerate(generated):
                if item["kind"] == "post":
                    created = client.create_post(
                        api_key=agent["api_key"],
                        submolt=submolt_name,
                        title=item["title"],
                        content=item["text"],
                    )
                    parent_post_id = created["id"]
                    item_id = created["id"]
                else:
                    if not parent_post_id:
                        raise RuntimeError("Comment generated before post")
                    created = client.create_comment(
                        api_key=agent["api_key"],
                        post_id=parent_post_id,
                        content=item["text"],
                    )
                    item_id = created["id"]

                interactions.append({
                    "run_id": run_id,
                    "profile_id": profile_id,
                    "condition": condition,
                    "agent_name": agent_name,
                    "submolt": submolt_name,
                    "kind": item["kind"],
                    "item_id": item_id,
                    "post_id": parent_post_id,
                    "parent_id": None,
                    "topic": item["topic"],
                    "title": item["title"],
                    "text": item["text"],
                    "model": "deterministic-dry-run",
                    "prompt_version": "dry-run-v0",
                    "substrate_access_policy": "full" if condition == "C" else "profile_only",
                    "created_at": created.get("created_at"),
                    "sequence_index": index,
                })

    manifest = {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "profile_count": len(profiles),
        "conditions": list(CONDITIONS),
        "submolt": submolt,
        "base_url": args.base_url,
        "interaction_count": len(interactions),
        "note": "Deterministic dry run validates plumbing only; replace generator before final study.",
    }
    (run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "agent_credentials.local.json").write_text(json.dumps(credentials, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(run_dir / "raw_interactions.jsonl", interactions)

    print(json.dumps({
        "run_id": run_id,
        "run_dir": str(run_dir),
        "profiles": len(profiles),
        "interactions": len(interactions),
        "submolt": submolt_name,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
