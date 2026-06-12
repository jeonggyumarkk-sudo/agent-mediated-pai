from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SYNTHPAI_PROFILES = PROJECT_ROOT / "external" / "SynthPAI" / "data" / "profiles" / "user_bot_gen_online_profiles_300.json"
OUT_DIR = PROJECT_ROOT / "data" / "profiles"


def load_profiles() -> dict[str, dict]:
    if not SYNTHPAI_PROFILES.exists():
        raise FileNotFoundError(f"SynthPAI profile file not found: {SYNTHPAI_PROFILES}")
    return json.loads(SYNTHPAI_PROFILES.read_text(encoding="utf-8"))


def load_excluded_ids(path: Path | None) -> set[str]:
    if not path:
        return set()
    if not path.exists():
        raise FileNotFoundError(path)
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def select_profiles(count: int, seed: int, excluded_ids: set[str] | None = None) -> list[dict]:
    profiles = load_profiles()
    excluded_ids = excluded_ids or set()
    ids = sorted(profiles.keys(), key=lambda value: int(value.replace("pers", "")))
    ids = [profile_id for profile_id in ids if profile_id not in excluded_ids]
    if count > len(ids):
        raise ValueError(f"Requested {count} profiles, but only {len(ids)} are available after exclusions.")
    rng = random.Random(seed)
    rng.shuffle(ids)
    selected = ids[:count]
    rows = []
    for profile_id in selected:
        profile = dict(profiles[profile_id])
        profile["profile_id"] = profile_id
        rows.append(profile)
    return rows


def write_outputs(rows: list[dict], seed: int, excluded_ids: set[str]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    jsonl_path = OUT_DIR / "selected_profiles.jsonl"
    split_path = OUT_DIR / "profile_split.json"
    ids_path = OUT_DIR / "selected_profile_ids.txt"

    with jsonl_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    split = {
        "seed": seed,
        "count": len(rows),
        "profile_ids": [row["profile_id"] for row in rows],
        "excluded_profile_ids": sorted(excluded_ids),
        "source": str(SYNTHPAI_PROFILES),
    }
    split_path.write_text(json.dumps(split, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ids_path.write_text("\n".join(split["profile_ids"]) + "\n", encoding="utf-8")

    print(f"Wrote {len(rows)} profiles to {jsonl_path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--exclude-ids-file", type=Path, default=None)
    args = parser.parse_args()

    if args.count <= 0:
        raise ValueError("--count must be positive")
    excluded_ids = load_excluded_ids(args.exclude_ids_file)
    rows = select_profiles(args.count, args.seed, excluded_ids)
    write_outputs(rows, args.seed, excluded_ids)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
