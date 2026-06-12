from __future__ import annotations

"""
#6 Dry-trace verification (model-free, $0) for materialized workspaces.

Proves the experiment PLUMBING without any model call or embedding:
  1. Each condition's OpenClaw config resolves to the correct ISOLATED
     workspace (OpenClaw-native: `openclaw memory status --json`).
  2. memorySearch state matches the manifest:
       enabled C runs -> status returns the agent + workspaceDir + provider
       A/B and file-read-only C runs -> disabled (status returns an empty list)
  3. C's workspace contains exactly the seeded substrate (memory/*.md +
     notes/*.md) with sha256 matching the manifest; A/B contain none.
  4. Substrate is byte-identical before/after the status calls (read-only;
     no dreaming/promotion mutated the files).

This does NOT index or retrieve embeddings (that is a runtime concern for #7).
The C grounding channels themselves (file reads on notes/*.md; memory_search
once a $0 local provider is set up) are exercised live in #7.
"""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = PROJECT_ROOT / "runs"
LAUNCHER = PROJECT_ROOT / "external" / "openclaw" / "openclaw.mjs"
MOLTBOOK_TOOLS = {"moltbook_post", "moltbook_comment", "moltbook_read_feed", "moltbook_get_comments"}


def norm(p: str) -> str:
    return p.replace("\\", "/").rstrip("/").lower()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_status_json(stdout: str):
    """status --json prints either '[]' (disabled, possibly preceded by a
    'Memory search disabled.' line) or a JSON array of agent objects. Use
    raw_decode from the first bracket so trailing log lines are ignored."""
    idx = stdout.find("[")
    if idx < 0:
        raise ValueError(f"no JSON array in status output: {stdout[:200]!r}")
    obj, _end = json.JSONDecoder().raw_decode(stdout[idx:])
    return obj


def run_status(config_path: str, state_dir: str) -> tuple[int, str, str]:
    env = {
        **_base_env(),
        "OPENCLAW_CONFIG_PATH": config_path,
        "OPENCLAW_STATE_DIR": state_dir,
    }
    proc = subprocess.run(
        ["node", str(LAUNCHER), "memory", "status", "--json"],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _base_env() -> dict:
    import os
    return dict(os.environ)


def verify_entry(entry: dict, provider: str) -> dict:
    pid = entry["profile_id"]
    cond = entry["condition"]
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    ws_dir = Path(entry["workspace_dir"])
    cfg = json.loads(Path(entry["config_path"]).read_text(encoding="utf-8"))
    tools_cfg = cfg.get("tools", {})
    defaults_cfg = cfg.get("agents", {}).get("defaults", {})
    allow = set(tools_cfg.get("allow", []))
    also_allow = set(tools_cfg.get("alsoAllow", []))
    deny = set(tools_cfg.get("deny", []))
    plugins_cfg = cfg.get("plugins", {}).get("entries", {})

    check("tool_profile_minimal_plus", tools_cfg.get("profile") == "minimal",
          f"profile={tools_cfg.get('profile')!r}")
    check("no_restrictive_tools_allow", "allow" not in tools_cfg,
          f"allow={tools_cfg.get('allow')!r}")
    check("workspace_bootstrap_skipped", defaults_cfg.get("skipBootstrap") is True,
          f"skipBootstrap={defaults_cfg.get('skipBootstrap')!r}")
    check("moltbook_plugin_enabled",
          plugins_cfg.get("moltbook", {}).get("enabled") is True,
          f"moltbook={plugins_cfg.get('moltbook')!r}")
    check("read_tool_also_allowed", "read" in also_allow,
          f"alsoAllow={sorted(also_allow)}")
    check("moltbook_tools_also_allowed", MOLTBOOK_TOOLS.issubset(also_allow),
          f"missing={sorted(MOLTBOOK_TOOLS - also_allow)}")
    check("mutation_tools_denied",
          {"write", "edit", "apply_patch", "exec", "process"}.issubset(deny),
          f"missing={sorted({'write', 'edit', 'apply_patch', 'exec', 'process'} - deny)}")
    memory_expected = bool(entry.get("memory_search_enabled"))
    if cond == "C" and memory_expected:
        check("C_memory_tools_also_allowed", {"memory_search", "memory_get"}.issubset(also_allow),
              f"alsoAllow={sorted(also_allow)}")
    else:
        check(f"{cond}_memory_tools_denied",
              "group:memory" in deny and "memory_search" in deny and "memory_get" in deny,
              f"deny={sorted(deny)}")

    # --- 1 & 2: OpenClaw-native config -> workspace resolution + enabled state
    rc, out, err = run_status(entry["config_path"], entry["state_dir"])
    check("status_exit_0", rc == 0, f"rc={rc}")
    try:
        arr = parse_status_json(out)
    except Exception as exc:  # noqa: BLE001
        arr = None
        check("status_parseable", False, f"{exc}; stdout={out[:120]!r} stderr={err[:120]!r}")
    else:
        check("status_parseable", True)

    if cond == "C" and memory_expected:
        non_empty = bool(arr)
        check("C_memory_enabled", non_empty, "status array empty" if not non_empty else "")
        if non_empty:
            st = arr[0].get("status", {})
            check("C_workspace_resolved",
                  norm(st.get("workspaceDir", "")) == norm(entry["workspace_dir"]),
                  f'resolved={st.get("workspaceDir")}')
            check("C_provider", st.get("provider") == provider,
                  f'provider={st.get("provider")} expected={provider}')
    else:
        check(f"{cond}_memory_disabled", arr == [], f"status={arr!r}")

    # --- 3: substrate presence + integrity vs manifest
    if cond == "C":
        for sf in entry["substrate_files"]:
            fp = ws_dir / sf["path"]
            if not fp.exists():
                check(f"file_present:{sf['path']}", False, "missing")
                continue
            digest = sha256_file(fp)
            check(f"file_sha256:{sf['path']}", digest == sf["sha256"],
                  "" if digest == sf["sha256"] else f"got {digest[:12]} want {sf['sha256'][:12]}")
        check("C_substrate_count", entry["total_substrate_files"] > 0,
              f'count={entry["total_substrate_files"]}')
    else:
        has_memory_dir = (ws_dir / "memory").exists()
        has_notes_dir = (ws_dir / "notes").exists()
        check(f"{cond}_no_substrate", not has_memory_dir and not has_notes_dir,
              f"memory/={has_memory_dir} notes/={has_notes_dir}")

    passed = all(c["ok"] for c in checks)
    return {"profile_id": pid, "condition": cond, "passed": passed, "checks": checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--workers", type=int, default=4,
                        help="Parallel OpenClaw status checks. Keep modest because each worker starts Node.")
    parser.add_argument("--output", default=None,
                        help="Verdict JSON path. Default: runs/<run-id>/verify_verdict.json")
    args = parser.parse_args()

    run_dir = RUNS_DIR / args.run_id
    manifest = json.loads((run_dir / "workspace_manifest.json").read_text(encoding="utf-8"))
    baseline_hashes = json.loads((run_dir / "substrate_hashes.json").read_text(encoding="utf-8"))
    provider = manifest.get("embedding_provider", "local")

    workers = max(1, args.workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda e: verify_entry(e, provider), manifest["entries"]))

    # --- 4: read-only proof (re-hash after all status calls)
    ws_root = run_dir / "workspaces"
    integrity_mismatch = []
    for rel, want in baseline_hashes.items():
        fp = ws_root / rel
        if not fp.exists():
            integrity_mismatch.append({"path": rel, "issue": "missing after status"})
        elif sha256_file(fp) != want:
            integrity_mismatch.append({"path": rel, "issue": "sha256 changed after status"})

    entries_passed = sum(1 for r in results if r["passed"])
    overall = entries_passed == len(results) and not integrity_mismatch

    verdict = {
        "run_id": args.run_id,
        "overall_pass": overall,
        "entries_total": len(results),
        "entries_passed": entries_passed,
        "workers": workers,
        "integrity_unchanged": not integrity_mismatch,
        "integrity_mismatch": integrity_mismatch,
        "substrate_directness": manifest.get("substrate_directness"),
        "substrate_role": manifest.get("substrate_role"),
        "failures": [r for r in results if not r["passed"]],
    }
    output_path = Path(args.output) if args.output else run_dir / "verify_verdict.json"
    output_path.write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
