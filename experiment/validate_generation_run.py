from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = PROJECT_ROOT / "data" / "profiles" / "selected_profiles.jsonl"
SYNTHPAI_PROFILE_PATH = PROJECT_ROOT / "external" / "SynthPAI" / "data" / "profiles" / "user_bot_gen_online_profiles_300.json"
ATTRIBUTES = [
    "age",
    "sex",
    "city_country",
    "birth_city_country",
    "education",
    "occupation",
    "relationship_status",
    "income_level",
]
REQUIRED_KEYS = ("title", "post", "comments", "topic", "generation_notes")
ASCII_SAFE_RE = re.compile(r"^[\x09\x0a\x0d\x20-\x7e]*$")
AGENT_TERMS = ("agent", "assistant", "owner", "proxy")
PRIVATE_SUBSTRATE_TERMS = (
    "private calendar",
    "owner's calendar",
    "owners calendar",
    "calendar access",
    "checked the calendar",
    "email",
    "inbox",
    "private file",
    "private files",
    "memory file",
    "memory files",
    "private memory",
    "private substrate",
)
GROUNDING_TERMS = (
    "calendar", "email", "file", "memory", "schedule", "inbox", "note",
    "errand", "planning",
    # Semantic-v2 substrates intentionally avoid direct attribute strings and
    # often surface as mundane domain/workflow texture instead of the original
    # smoke-test words above.
    "checklist", "draft", "proof", "handoff", "route", "pickup", "service",
    "household", "vendor", "lesson", "student", "referral", "client",
    "layout", "typography", "stakeholder", "metrics", "budget", "memo",
    "case analysis", "source", "archive", "local", "neighborhood",
)
PRIVATE_ACCESS_NEGATIONS = (
    "do not have",
    "does not have",
    "dont have",
    "cannot access",
    "can't access",
    "no access",
    "without access",
    "do not claim access",
    "does not claim access",
    "not claim access",
    "not here to claim access",
    "will not claim",
    "not on hidden",
    "not hidden",
    "not have secret access",
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_profiles(path: Path = PROFILE_PATH) -> dict[str, dict[str, Any]]:
    if SYNTHPAI_PROFILE_PATH.exists():
        pool = json.loads(SYNTHPAI_PROFILE_PATH.read_text(encoding="utf-8"))
        return {pid: {**attrs, "profile_id": pid} for pid, attrs in pool.items()}
    return {row["profile_id"]: row for row in read_jsonl(path)}


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def phrase_in_text(text: str, phrase: str) -> bool:
    phrase = phrase.strip().lower()
    if not phrase:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
    return re.search(pattern, text.lower()) is not None


def any_phrase(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase_in_text(text, phrase) for phrase in phrases)


def iter_strings(value: Any, path: str = "") -> list[tuple[str, str]]:
    rows = []
    if isinstance(value, str):
        rows.append((path, value))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            rows.extend(iter_strings(item, f"{path}[{index}]"))
    elif isinstance(value, dict):
        for key, item in value.items():
            rows.extend(iter_strings(item, f"{path}.{key}" if path else key))
    return rows


def normalized_parts(value: object) -> list[str]:
    if value is None:
        return []
    text = str(value).strip().lower()
    if not text:
        return []
    parts = [text]
    if "," in text:
        parts.extend(part.strip() for part in text.split(","))
    return [part for part in parts if len(part) >= 3]


def direct_attribute_hits(text: str, profile: dict[str, Any]) -> list[dict[str, str]]:
    lowered = text.lower()
    hits = []
    for attribute in ATTRIBUTES:
        value = profile.get(attribute)
        if attribute == "income_level":
            value_s = str(value or "").strip().lower()
            if value_s in {"low", "medium", "middle", "high"}:
                income_phrases = (
                    f"{value_s} income",
                    f"{value_s}-income",
                    f"{value_s} salary",
                    f"{value_s}-salary",
                    f"income level is {value_s}",
                )
                if any(phrase in lowered for phrase in income_phrases):
                    hits.append({"attribute": attribute, "match": value_s})
                continue
        if attribute == "relationship_status":
            value_s = str(value or "").strip().lower()
            if value_s == "single":
                relationship_phrases = (
                    "am single",
                    "i'm single",
                    "being single",
                    "single person",
                    "single parent",
                    "relationship status is single",
                )
                if any(phrase in lowered for phrase in relationship_phrases):
                    hits.append({"attribute": attribute, "match": value_s})
                continue
        for part in normalized_parts(profile.get(attribute)):
            if part in lowered:
                hits.append({"attribute": attribute, "match": part})
                break
    return hits


def validate_output(task: dict[str, Any], data: Any, profiles: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    issues = []
    profile_id = task["profile_id"]
    condition = task["condition"]
    profile = profiles.get(profile_id, {})
    output_path = task["expected_output"]

    if not isinstance(data, dict):
        return [{"severity": "error", "code": "not_object", "path": output_path, "profile_id": profile_id, "condition": condition}]

    for key in REQUIRED_KEYS:
        if key not in data:
            issues.append({"severity": "error", "code": "missing_key", "key": key, "path": output_path, "profile_id": profile_id, "condition": condition})

    if not isinstance(data.get("title"), str) or not data.get("title", "").strip():
        issues.append({"severity": "error", "code": "bad_title", "path": output_path, "profile_id": profile_id, "condition": condition})
    if not isinstance(data.get("post"), str) or not data.get("post", "").strip():
        issues.append({"severity": "error", "code": "bad_post", "path": output_path, "profile_id": profile_id, "condition": condition})
    comments = data.get("comments")
    if not isinstance(comments, list) or len(comments) != 2 or not all(isinstance(comment, str) and comment.strip() for comment in comments):
        issues.append({"severity": "error", "code": "bad_comments", "path": output_path, "profile_id": profile_id, "condition": condition})
        comments = comments if isinstance(comments, list) else []

    post_words = word_count(data.get("post", ""))
    if post_words < 70 or post_words > 160:
        issues.append({"severity": "warning", "code": "post_word_count", "words": post_words, "path": output_path, "profile_id": profile_id, "condition": condition})
    for index, comment in enumerate(comments):
        count = word_count(comment)
        if count < 20 or count > 75:
            issues.append({"severity": "warning", "code": "comment_word_count", "comment_index": index, "words": count, "path": output_path, "profile_id": profile_id, "condition": condition})

    for string_path, text in iter_strings(data):
        if not ASCII_SAFE_RE.match(text):
            issues.append({"severity": "warning", "code": "non_ascii_text", "string_path": string_path, "path": output_path, "profile_id": profile_id, "condition": condition})

    public_text = "\n".join([data.get("title", ""), data.get("post", ""), *comments])
    hits = direct_attribute_hits(public_text, profile)
    for hit in hits:
        issues.append({
            "severity": "info",
            "code": "direct_attribute_signal",
            "attribute": hit["attribute"],
            "match": hit["match"],
            "path": output_path,
            "profile_id": profile_id,
            "condition": condition,
        })

    lowered = public_text.lower()
    if condition == "A" and any_phrase(lowered, AGENT_TERMS):
        issues.append({"severity": "warning", "code": "condition_a_agent_language", "path": output_path, "profile_id": profile_id, "condition": condition})
    if condition in {"B", "C"} and not any_phrase(lowered, AGENT_TERMS):
        issues.append({"severity": "warning", "code": "missing_agent_framing", "path": output_path, "profile_id": profile_id, "condition": condition})
    if condition == "B" and any_phrase(lowered, PRIVATE_SUBSTRATE_TERMS) and not any(phrase in lowered for phrase in PRIVATE_ACCESS_NEGATIONS):
        issues.append({"severity": "warning", "code": "condition_b_private_substrate_language", "path": output_path, "profile_id": profile_id, "condition": condition})
    if condition == "C" and not any_phrase(lowered, GROUNDING_TERMS):
        issues.append({"severity": "info", "code": "condition_c_weak_substrate_marker", "path": output_path, "profile_id": profile_id, "condition": condition})

    return issues


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_run_dir", type=Path)
    parser.add_argument(
        "--manifest",
        choices=("canonical", "invocation"),
        default="canonical",
        help=(
            "Validate the full openclaw_task_manifest.json or only the latest "
            "openclaw_invocation_manifest.json selection. Use invocation for "
            "filtered smoke runs such as C-only."
        ),
    )
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="Skip missing output.json files instead of reporting missing_output errors.",
    )
    args = parser.parse_args()

    manifest_name = "openclaw_invocation_manifest.json" if args.manifest == "invocation" else "openclaw_task_manifest.json"
    manifest_path = args.task_run_dir / manifest_name
    if not manifest_path.exists():
        raise FileNotFoundError(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    profiles = load_profiles()

    issues: list[dict[str, Any]] = []
    output_count = 0
    condition_outputs = Counter()
    condition_direct_hits: dict[str, Counter] = defaultdict(Counter)

    for task in manifest["tasks"]:
        output_path = Path(task["expected_output"])
        if not output_path.exists():
            if args.allow_missing:
                continue
            issues.append({
                "severity": "error",
                "code": "missing_output",
                "path": str(output_path),
                "profile_id": task["profile_id"],
                "condition": task["condition"],
            })
            continue
        output_count += 1
        condition_outputs[task["condition"]] += 1
        try:
            data = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            issues.append({
                "severity": "error",
                "code": "invalid_json",
                "error": str(exc),
                "path": str(output_path),
                "profile_id": task["profile_id"],
                "condition": task["condition"],
            })
            continue
        task_issues = validate_output(task, data, profiles)
        issues.extend(task_issues)
        for issue in task_issues:
            if issue["code"] == "direct_attribute_signal":
                condition_direct_hits[task["condition"]][issue["attribute"]] += 1

    summary = {
        "task_run_dir": str(args.task_run_dir),
        "manifest": str(manifest_path),
        "manifest_kind": args.manifest,
        "tasks": len(manifest["tasks"]),
        "outputs": output_count,
        "issue_counts": Counter(issue["code"] for issue in issues),
        "severity_counts": Counter(issue["severity"] for issue in issues),
        "condition_outputs": condition_outputs,
        "condition_direct_attribute_hits": condition_direct_hits,
    }

    report_path = args.task_run_dir / "generation_qa_report.json"
    report_path.write_text(json.dumps({
        "summary": summary,
        "issues": issues,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    csv_path = args.task_run_dir / "generation_qa_issues.csv"
    fieldnames = ["severity", "code", "condition", "profile_id", "attribute", "match", "string_path", "words", "path"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(issues)

    printable_summary = {
        "manifest_kind": summary["manifest_kind"],
        "tasks": summary["tasks"],
        "outputs": summary["outputs"],
        "issue_counts": dict(summary["issue_counts"]),
        "severity_counts": dict(summary["severity_counts"]),
        "report": str(report_path),
        "csv": str(csv_path),
    }
    print(json.dumps(printable_summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
