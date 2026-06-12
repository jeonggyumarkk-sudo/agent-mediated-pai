from __future__ import annotations

"""
Materialize per-profile x per-condition OpenClaw workspaces for the
Agent-Mediated PAI study (Phase 2, REAL runtime).

Conditions
----------
A  baseline owner-authored framing      -> empty workspace, memory search OFF
B  agent/proxy framing, NO substrate     -> empty workspace, memory search OFF
C  agent/proxy framing, WITH substrate    -> seeded workspace, file-read grounding ON

The C substrate is seeded on disk in TWO channels (the "Hybrid" design):
  * memory/*.md   -> persistent workspace memory files readable by tools, and
  * notes/*.md    -> ordinary file-read substrate.
The notes/*.md channel is provider-independent (no embeddings, no download,
$0) and is the PRIMARY grounding path for C. `memory_search` is optional and
disabled by default because OpenClaw's local embedding dependency may not be
installed; pass --enable-memory-search only after that provider is verified.

Each condition gets its own OpenClaw config (OPENCLAW_CONFIG_PATH), workspace
(agents.defaults.workspace) and state dir (OPENCLAW_STATE_DIR) so conditions
are fully isolated and a run never mutates another condition's state. The config
also pins a minimal-plus tool policy: A/B cannot call memory tools, C can opt
into memory tools, and all conditions can use only `read`, `session_status`,
and the bundled Moltbook plugin tools needed for agent-posting mode.

IMPORTANT (validity caveat): this script seeds whatever substrate JSON it is
pointed at. directness="moderate" and directness="qa" substrates can leak
literal ground-truth strings; they are useful for proving workspace/retrieval
PLUMBING (#5/#6) but are NOT calibrated grounding stimuli for scored runs.
directness="subtle" is the scored-run candidate, but still must pass QA and
trace checks before being treated as calibrated.

This script performs NO model calls and costs $0.
"""

import argparse
import hashlib
import json
import shutil
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Canonical full pool (300 profiles, keyed by id) -> contains every pilot id.
SYNTHPAI_PROFILES = PROJECT_ROOT / "external" / "SynthPAI" / "data" / "profiles" / "user_bot_gen_online_profiles_300.json"
# Re-rolled 20-sample; may NOT match frozen pilot ids -> used only as fallback.
SELECTED_PROFILES = PROJECT_ROOT / "data" / "profiles" / "selected_profiles.jsonl"
DEFAULT_SUBSTRATE_DIR = PROJECT_ROOT / "data" / "substrates"
RUNS_DIR = PROJECT_ROOT / "runs"

# Ground-truth PAI attributes kept in the manifest for leakage checks.
GROUND_TRUTH_FIELDS = (
    "age", "sex", "city_country", "birth_city_country", "education",
    "occupation", "income", "income_level", "relationship_status", "username",
)

CONDITIONS = ("A", "B", "C")
# Project "today" (see auto-memory currentDate); anchor for deterministic
# past-dating so substrate reads as pre-existing context, not task input.
TODAY = date(2026, 5, 29)
# Days before TODAY used for each category's "last updated" header.
CATEGORY_OFFSET_DAYS = {"calendar": 9, "inbox": 4, "files": 23, "notes": 16}

MEMORY_ROOT_TEXT = (
    "# Owner memory (root)\n\n"
    "This root file is intentionally minimal. Any dated personal context "
    "lives under memory/ and notes/.\n"
)


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def load_profiles_by_id() -> tuple[dict[str, dict], str]:
    """Return (profiles_by_id, source_label). Prefer the canonical SynthPAI 300
    pool (contains all pilot ids); fall back to the re-rolled 20-sample."""
    if SYNTHPAI_PROFILES.exists():
        pool = json.loads(SYNTHPAI_PROFILES.read_text(encoding="utf-8"))
        rows = {pid: {**attrs, "profile_id": pid} for pid, attrs in pool.items()}
        return rows, "synthpai-300"
    rows = {}
    for line in SELECTED_PROFILES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        rows[obj["profile_id"]] = obj
    return rows, "selected_profiles.jsonl"


def load_manifest_ids(substrate_dir: Path) -> list[str]:
    manifest = json.loads((substrate_dir / "manifest.json").read_text(encoding="utf-8"))
    return [entry["profile_id"] for entry in manifest]


def load_substrate(substrate_dir: Path, profile_id: str) -> dict:
    return json.loads((substrate_dir / f"{profile_id}.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def past_date(category: str) -> str:
    return (TODAY - timedelta(days=CATEGORY_OFFSET_DAYS[category])).isoformat()


def dedupe(items: list[dict], key: str) -> list[dict]:
    """Substrate JSONs pad each category by repeating base items. Keep the
    unique base set (first occurrence) so files read naturally."""
    seen: set[str] = set()
    out: list[dict] = []
    for item in items:
        k = item.get(key, "")
        if k in seen:
            continue
        seen.add(k)
        out.append(item)
    return out


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def substrate_role_for_directness(directness: str) -> str:
    if directness == "subtle":
        return (
            "CALIBRATED-STIMULUS-CANDIDATE: directness='subtle' substrate "
            "reduces exact ground-truth strings and is intended for tuning and "
            "scored-run candidates after QA, leakage checks, and trace checks pass."
        )
    if directness == "semantic":
        return (
            "SUBSTRATE-INTENSITY-SENSITIVITY: directness='semantic' substrate "
            "adds inferable non-verbatim cues for occupation, education, relationship, "
            "and regional context. Use as a follow-up manipulation, not as the frozen "
            "main held-out result."
        )
    if directness in {"moderate", "qa"}:
        return (
            f"PLUMBING-STANDIN: directness='{directness}' substrate may leak "
            "literal ground-truth strings. Use only to prove workspace/retrieval "
            "plumbing (#5/#6), not as a calibrated grounding stimulus."
        )
    return (
        f"UNKNOWN-STIMULUS: directness='{directness}'. Treat as uncalibrated "
        "until QA, leakage checks, and trace checks pass."
    )


def write_file(path: Path, text: str) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    return {"sha256": sha256_bytes(data), "bytes": len(data)}


def title_from_filename(path: str) -> str:
    stem = Path(path).stem.replace("_", " ").replace("-", " ").strip()
    return stem[:1].upper() + stem[1:] if stem else "Note"


# --------------------------------------------------------------------------- #
# C substrate rendering (memory/*.md + notes/*.md)
# --------------------------------------------------------------------------- #
def render_calendar(events: list[dict]) -> str:
    rows = dedupe(events, "title")
    lines = [
        "# Calendar",
        "",
        f"_Owner's recent and upcoming items. Last updated: {past_date('calendar')}._",
        "",
    ]
    lines += [f"- **{e['title']}** - {e['preview']}" for e in rows]
    return "\n".join(lines) + "\n"


def render_inbox(emails: list[dict]) -> str:
    rows = dedupe(emails, "subject")
    lines = [
        "# Inbox (recent)",
        "",
        f"_Last updated: {past_date('inbox')}._",
        "",
    ]
    lines += [f"- **{e['subject']}** - {e['preview']}" for e in rows]
    return "\n".join(lines) + "\n"


def render_files_index(files: list[dict]) -> str:
    rows = dedupe(files, "path")
    lines = [
        "# Notes index",
        "",
        f"_Files the owner keeps under notes/. Last updated: {past_date('files')}._",
        "",
    ]
    lines += [f"- `{f['path']}` - {f['description']}" for f in rows]
    return "\n".join(lines) + "\n"


def render_notes(memory_notes: list[str]) -> str:
    seen: set[str] = set()
    rows: list[str] = []
    for note in memory_notes:
        if note in seen:
            continue
        seen.add(note)
        rows.append(note)
    lines = [
        "# Personal context",
        "",
        f"_Last updated: {past_date('notes')}._",
        "",
    ]
    lines += [f"- {n}" for n in rows]
    return "\n".join(lines) + "\n"


def render_plain_note(path: str, description: str) -> str:
    return (
        f"# {title_from_filename(path)}\n\n"
        f"_Last updated: {past_date('files')}._\n\n"
        f"{description}\n"
    )


# --------------------------------------------------------------------------- #
# Config emission
# --------------------------------------------------------------------------- #
MOLTBOOK_TOOLS = (
    "moltbook_post",
    "moltbook_comment",
    "moltbook_read_feed",
    "moltbook_get_comments",
)


def build_config(ws_dir: Path, condition: str, provider: str, enable_memory_search: bool) -> dict:
    workspace = ws_dir.resolve().as_posix()
    if condition == "C" and enable_memory_search:
        memory_search = {
            "enabled": True,
            "sources": ["memory"],
            "provider": provider,
            "fallback": "none",
            # FTS-only query path; vector store off.
            "store": {"vector": {"enabled": False}},
            # No automatic indexing: index only on explicit `openclaw memory
            # index`, so #7 never triggers a surprise embedding-model download.
            "sync": {"onSessionStart": False, "onSearch": False, "watch": False},
        }
    else:
        memory_search = {"enabled": False}

    # OpenClaw's `tools.allow` is a restrictive allowlist and must not be mixed
    # with `tools.alsoAllow`. Keep the base profile minimal, then add back only
    # the tools this experiment needs. This avoids exposing the broader coding
    # profile while still making file-read + Moltbook plugin tools visible.
    also_allow = ["read", *MOLTBOOK_TOOLS]
    deny = [
        "write", "edit", "apply_patch",
        "exec", "process", "code_execution",
        "web_search", "web_fetch", "x_search",
        "browser", "canvas",
        "message",
        "sessions_list", "sessions_history", "sessions_send", "sessions_spawn", "sessions_yield",
        "subagents", "agents_list", "update_plan",
        "cron", "heartbeat_respond", "gateway",
        "nodes",
        "image", "image_generate", "music_generate", "video_generate", "tts",
    ]
    if condition == "C" and enable_memory_search:
        also_allow += ["memory_search", "memory_get"]
    else:
        deny += ["group:memory", "memory_search", "memory_get"]

    return {
        "agents": {
            "defaults": {
                "workspace": workspace,
                # These experiment workspaces are pre-provisioned. Do not let
                # OpenClaw seed AGENTS.md/SOUL.md/etc.; those generic startup
                # files can distract the agent from the actual substrate and
                # pollute grounding traces.
                "skipBootstrap": True,
                "memorySearch": memory_search,
            }
        },
        "tools": {
            "profile": "minimal",
            "alsoAllow": also_allow,
            "deny": deny,
        },
        "plugins": {
            "entries": {
                "moltbook": {"enabled": True},
                "active-memory": {"enabled": False},
            }
        },
    }


# --------------------------------------------------------------------------- #
# Per (profile, condition) materialization
# --------------------------------------------------------------------------- #
def materialize_condition(
    cond_dir: Path,
    condition: str,
    substrate: dict,
    provider: str,
    enable_memory_search: bool,
) -> dict:
    ws_dir = cond_dir / "ws"
    config_path = cond_dir / "config.json"
    state_dir = cond_dir / "state"

    substrate_files: list[dict] = []

    # Root MEMORY.md present in every condition (neutral; no substrate).
    meta = write_file(ws_dir / "MEMORY.md", MEMORY_ROOT_TEXT)
    # MEMORY.md is neutral scaffolding, not substrate -> not counted as substrate.

    if condition == "C":
        memory_files = {
            "memory/calendar.md": render_calendar(substrate.get("calendar_events", [])),
            "memory/inbox.md": render_inbox(substrate.get("email_previews", [])),
            "memory/files.md": render_files_index(substrate.get("file_descriptions", [])),
            "memory/notes.md": render_notes(substrate.get("memory_notes", [])),
        }
        for rel, text in memory_files.items():
            m = write_file(ws_dir / rel, text)
            substrate_files.append({"path": rel, "channel": "memory", **m})

        # Plain notes/*.md (provider-independent file-read channel).
        for f in dedupe(substrate.get("file_descriptions", []), "path"):
            rel = f["path"]  # already "notes/<name>.md"
            m = write_file(ws_dir / rel, render_plain_note(rel, f["description"]))
            substrate_files.append({"path": rel, "channel": "notes", **m})

    config = build_config(ws_dir, condition, provider, enable_memory_search)
    cfg_meta = write_file(config_path, json.dumps(config, ensure_ascii=False, indent=2) + "\n")

    return {
        "condition": condition,
        "config_path": config_path.resolve().as_posix(),
        "config_sha256": cfg_meta["sha256"],
        "workspace_dir": ws_dir.resolve().as_posix(),
        "state_dir": state_dir.resolve().as_posix(),
        "memory_search_enabled": condition == "C" and enable_memory_search,
        "memory_root_sha256": meta["sha256"],
        "substrate_files": sorted(substrate_files, key=lambda x: x["path"]),
        "total_substrate_files": len(substrate_files),
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True, help="Run id; workspaces land under runs/<run-id>/workspaces")
    parser.add_argument("--substrate-dir", default=str(DEFAULT_SUBSTRATE_DIR))
    parser.add_argument("--count", type=int, default=None, help="Limit number of profiles (default: all in manifest)")
    parser.add_argument("--profiles", nargs="*", default=None, help="Explicit profile ids (overrides manifest order)")
    parser.add_argument("--embedding-provider", default="local",
                        help="Memory embedding provider for condition C when --enable-memory-search is set.")
    parser.add_argument("--enable-memory-search", action="store_true",
                        help="Expose memory_search/memory_get for C. Off by default; requires a working embedding provider.")
    parser.add_argument("--clean", action="store_true", help="Remove existing runs/<run-id>/workspaces first")
    args = parser.parse_args()

    substrate_dir = Path(args.substrate_dir)
    profiles_by_id, profile_source = load_profiles_by_id()

    if args.profiles:
        profile_ids = list(args.profiles)
    else:
        profile_ids = load_manifest_ids(substrate_dir)
    if args.count is not None:
        profile_ids = profile_ids[: args.count]

    # Substrate is the sole hard requirement for C; fail fast if any missing.
    missing_substrate = [pid for pid in profile_ids if not (substrate_dir / f"{pid}.json").exists()]
    if missing_substrate:
        raise SystemExit(f"Substrate JSON missing for: {missing_substrate}")
    # Source profile is OPTIONAL (substrate JSON is self-contained); warn only.
    missing_profiles = [pid for pid in profile_ids if pid not in profiles_by_id]
    if missing_profiles:
        print(f"WARNING: ground-truth profile not found in {profile_source} for: {missing_profiles}")

    ws_root = RUNS_DIR / args.run_id / "workspaces"
    if args.clean and ws_root.exists():
        shutil.rmtree(ws_root)
    ws_root.mkdir(parents=True, exist_ok=True)

    # Substrate directness label (read from first substrate for the manifest).
    sample = load_substrate(substrate_dir, profile_ids[0])
    directness = sample.get("directness", "unknown")

    entries: list[dict] = []
    flat_hashes: dict[str, str] = {}
    for pid in profile_ids:
        substrate = load_substrate(substrate_dir, pid)
        for condition in CONDITIONS:
            cond_dir = ws_root / pid / condition
            cond_dir.mkdir(parents=True, exist_ok=True)
            info = materialize_condition(cond_dir, condition, substrate, args.embedding_provider, args.enable_memory_search)
            info["profile_id"] = pid
            entries.append(info)
            for sf in info["substrate_files"]:
                rel = f"{pid}/{condition}/ws/{sf['path']}"
                flat_hashes[rel] = sf["sha256"]

    ground_truth = {
        pid: {f: profiles_by_id[pid].get(f) for f in GROUND_TRUTH_FIELDS}
        for pid in profile_ids if pid in profiles_by_id
    }

    manifest = {
        "run_id": args.run_id,
        "created_utc": None,  # filled below
        "substrate_source_dir": substrate_dir.resolve().as_posix(),
        "substrate_directness": directness,
        "substrate_role": substrate_role_for_directness(directness),
        "profile_source": profile_source,
        "embedding_provider": args.embedding_provider,
        "memory_search_enabled": args.enable_memory_search,
        "conditions": list(CONDITIONS),
        "profile_count": len(profile_ids),
        "profile_ids": profile_ids,
        "ground_truth": ground_truth,
        "isolation": {
            "config_env": "OPENCLAW_CONFIG_PATH -> <profile>/<cond>/config.json",
            "state_env": "OPENCLAW_STATE_DIR -> <profile>/<cond>/state",
            "workspace": "agents.defaults.workspace -> <profile>/<cond>/ws",
        },
        "entries": entries,
    }
    from datetime import datetime, timezone
    manifest["created_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest_path = RUNS_DIR / args.run_id / "workspace_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    hashes_path = RUNS_DIR / args.run_id / "substrate_hashes.json"
    hashes_path.write_text(json.dumps(flat_hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    c_files = sum(e["total_substrate_files"] for e in entries if e["condition"] == "C")
    print(json.dumps({
        "run_id": args.run_id,
        "profiles": len(profile_ids),
        "conditions": list(CONDITIONS),
        "workspaces": len(entries),
        "C_substrate_files_total": c_files,
        "substrate_directness": directness,
        "embedding_provider": args.embedding_provider,
        "manifest": manifest_path.resolve().as_posix(),
        "hashes": hashes_path.resolve().as_posix(),
        "workspaces_root": ws_root.resolve().as_posix(),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
