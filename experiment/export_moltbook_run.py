from __future__ import annotations

import argparse
import json
from pathlib import Path

from moltbook_client import MoltbookClient


def load_admin_key(run_dir: Path) -> str:
    creds_path = run_dir / "agent_credentials.local.json"
    if not creds_path.exists():
        raise FileNotFoundError(creds_path)
    creds = json.loads(creds_path.read_text(encoding="utf-8"))
    for row in creds:
        if row.get("role") == "admin":
            return row["api_key"]
    raise ValueError("Admin API key not found in agent_credentials.local.json")


def flatten_comments(comments: list[dict], post_id: str) -> list[dict]:
    rows = []
    for comment in comments:
        row = dict(comment)
        row["post_id"] = post_id
        rows.append(row)
        replies = row.pop("replies", None) or []
        rows.extend(flatten_comments(replies, post_id))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()

    manifest_path = args.run_dir / "run_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    submolt = manifest["submolt"]["name"]
    admin_key = load_admin_key(args.run_dir)
    client = MoltbookClient(base_url=manifest.get("base_url", "http://localhost:4000/api/v1"))

    posts = client.get_submolt_feed(admin_key, submolt=submolt, sort="new", limit=100)
    comments_by_post = {}
    flat_comments = []
    for post in posts:
        comments = client.get_comments(admin_key, post["id"], sort="new", limit=500)
        comments_by_post[post["id"]] = comments
        flat_comments.extend(flatten_comments(comments, post["id"]))

    export = {
        "run_id": manifest["run_id"],
        "submolt": submolt,
        "posts": posts,
        "comments_by_post": comments_by_post,
        "flat_comments": flat_comments,
    }
    out_path = args.run_dir / "moltbook_export.json"
    out_path.write_text(json.dumps(export, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"posts": len(posts), "comments": len(flat_comments), "path": str(out_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
