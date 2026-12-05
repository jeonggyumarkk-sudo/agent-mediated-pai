from __future__ import annotations

import argparse
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
XAI_BASE_URL = "https://api.x.ai/v1"

# Current low-cost defaults checked 2026-05-29.
# Override with env vars if pricing/model choice changes.
DEFAULT_PRICES_PER_1M = {
    "gpt-5-nano": {"input": 0.05, "output": 0.40},
    "gpt-5-mini": {"input": 0.25, "output": 2.00},
    "openai/gpt-5-nano": {"input": 0.05, "output": 0.40},
    "openai/gpt-5.4-nano": {"input": 0.20, "output": 1.25},
    # xAI list price checked 2026-12-06 (docs.grok.com/developers/models).
    "grok-4.7": {"input": 2.00, "output": 6.00},
    "x-ai/grok-4.7": {"input": 2.00, "output": 6.00},
}


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def approx_tokens(text: str) -> int:
    # Conservative-ish English estimate for budget gating before the API call.
    return max(1, len(text) // 3)


def price_for(model: str) -> dict[str, float]:
    input_price = os.getenv("OPENAI_PRICE_INPUT_PER_1M")
    output_price = os.getenv("OPENAI_PRICE_OUTPUT_PER_1M")
    if input_price and output_price:
        return {"input": float(input_price), "output": float(output_price)}
    return DEFAULT_PRICES_PER_1M.get(model, DEFAULT_PRICES_PER_1M["gpt-5-nano"])


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    prices = price_for(model)
    return (input_tokens / 1_000_000) * prices["input"] + (output_tokens / 1_000_000) * prices["output"]


def provider_from_env(api_key: str) -> str:
    explicit = os.getenv("OPENAI_PROVIDER")
    if explicit:
        return explicit.strip().lower()
    if api_key.startswith("sk-or-"):
        return "openrouter"
    if api_key.startswith("xai-"):
        return "xai"
    return "openai"


def default_model_for(provider: str) -> str:
    if provider == "openrouter":
        return "openai/gpt-5.4-nano"
    if provider == "xai":
        return "grok-4.7"
    return "gpt-5-nano"


def endpoint_from_base(base_url: str, path: str) -> str:
    normalized = base_url.rstrip("/")
    if normalized.endswith("/responses") or normalized.endswith("/chat/completions"):
        return normalized
    return normalized + path


def sanitize_error_detail(detail: str, api_key: str) -> str:
    if api_key:
        detail = detail.replace(api_key, "<redacted-api-key>")
    detail = re.sub(r"sk-or-[A-Za-z0-9_\-*]+", "<redacted-api-key>", detail)
    detail = re.sub(r"sk-[A-Za-z0-9_\-*]+", "<redacted-api-key>", detail)
    return detail


def extract_openai_text(response: dict) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    chunks: list[str] = []
    for item in response.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and isinstance(content.get("text"), str):
                chunks.append(content["text"])
    return "\n".join(chunks).strip()


def extract_openrouter_text(response: dict) -> str:
    choices = response.get("choices", [])
    if not choices:
        return ""
    message = choices[0].get("message", {})
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        chunks = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                chunks.append(item["text"])
            elif isinstance(item, str):
                chunks.append(item)
        return "\n".join(chunks).strip()
    return ""


def call_json_api(url: str, api_key: str, body: dict, headers: dict[str, str]) -> dict:
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            **headers,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = sanitize_error_detail(exc.read().decode("utf-8", errors="replace"), api_key)
        raise RuntimeError(f"API call failed with HTTP {exc.code}: {detail}") from exc


def call_openai(api_key: str, model: str, prompt: str, max_output_tokens: int, temperature: float) -> dict:
    body = {
        "model": model,
        "input": prompt,
        "max_output_tokens": max_output_tokens,
        "temperature": temperature,
    }
    url = os.getenv("OPENAI_RESPONSES_URL", OPENAI_RESPONSES_URL)
    return call_json_api(url, api_key, body, {})


def call_openrouter(api_key: str, model: str, prompt: str, max_output_tokens: int, temperature: float) -> dict:
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENROUTER_BASE_URL") or OPENROUTER_BASE_URL
    url = endpoint_from_base(base_url, "/chat/completions")
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Return only valid JSON matching the requested output schema. Do not wrap it in Markdown.",
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_output_tokens,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    headers = {}
    referer = os.getenv("OPENAI_HTTP_REFERER") or os.getenv("OPENROUTER_HTTP_REFERER")
    title = os.getenv("OPENAI_APP_TITLE") or os.getenv("OPENROUTER_APP_TITLE")
    if referer:
        headers["HTTP-Referer"] = referer
    if title:
        headers["X-OpenRouter-Title"] = title
    return call_json_api(url, api_key, body, headers)


def call_xai(api_key: str, model: str, prompt: str, max_output_tokens: int, temperature: float) -> dict:
    """Grok via the xAI API (OpenAI-compatible Chat Completions).

    grok-4.x models reason before answering and reasoning tokens count against
    max_tokens, so callers should budget more output tokens than for nano models.
    Set XAI_REASONING_EFFORT (e.g. low/medium/high) to control reasoning depth.
    """
    base_url = os.getenv("XAI_BASE_URL") or XAI_BASE_URL
    url = endpoint_from_base(base_url, "/chat/completions")
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Return only valid JSON matching the requested output schema. Do not wrap it in Markdown.",
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_output_tokens,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    effort = os.getenv("XAI_REASONING_EFFORT")
    if effort:
        body["reasoning_effort"] = effort
    return call_json_api(url, api_key, body, {})


def parse_json_output(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()
    return json.loads(text)


def normalize_ascii_text(text: str) -> str:
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[ \t]+", " ", text).strip()


def normalize_output(value):
    if isinstance(value, str):
        return normalize_ascii_text(value)
    if isinstance(value, list):
        return [normalize_output(item) for item in value]
    if isinstance(value, dict):
        return {key: normalize_output(item) for key, item in value.items()}
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_run_dir", type=Path)
    parser.add_argument("--limit", type=int, default=None, help="Max tasks to generate this invocation.")
    parser.add_argument("--force", action="store_true", help="Regenerate output.json files that already exist.")
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env.local")
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("API key is missing. Put OPENROUTER_API_KEY or OPENAI_API_KEY in .env.local.")

    provider = provider_from_env(api_key)
    model = os.getenv("OPENAI_MODEL", default_model_for(provider))
    max_output_tokens = int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS", "450"))
    max_calls = int(os.getenv("OPENAI_MAX_CALLS", "3"))
    max_estimated_usd = float(os.getenv("OPENAI_MAX_ESTIMATED_USD", "0.02"))
    temperature = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
    if args.limit is not None:
        max_calls = min(max_calls, args.limit)

    manifest_path = args.task_run_dir / "openclaw_task_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    total_estimated = 0.0
    total_reported = 0.0
    calls = 0
    results = []
    for task in manifest["tasks"]:
        output_path = Path(task["expected_output"])
        if output_path.exists() and not args.force:
            continue
        if calls >= max_calls:
            break
        prompt_path = Path(task["prompt"])
        prompt = prompt_path.read_text(encoding="utf-8")
        estimated = estimate_cost_usd(model, approx_tokens(prompt), max_output_tokens)
        if total_estimated + estimated > max_estimated_usd:
            print(json.dumps({
                "stopped": "budget_guard",
                "next_task": task,
                "estimated_next_usd": estimated,
                "estimated_total_usd": total_estimated,
                "budget_usd": max_estimated_usd,
            }, ensure_ascii=False, indent=2))
            break

        if provider == "openrouter":
            response = call_openrouter(api_key, model, prompt, max_output_tokens, temperature)
            text = extract_openrouter_text(response)
        elif provider == "openai":
            response = call_openai(api_key, model, prompt, max_output_tokens, temperature)
            text = extract_openai_text(response)
        else:
            raise RuntimeError(f"Unsupported OPENAI_PROVIDER={provider!r}. Use 'openai' or 'openrouter'.")
        parsed = parse_json_output(text)
        if os.getenv("OPENAI_ASCII_OUTPUT", "true").strip().lower() not in {"0", "false", "no"}:
            parsed = normalize_output(parsed)
        output_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        usage = response.get("usage", {})
        actual_input = usage.get("input_tokens") or usage.get("prompt_tokens") or approx_tokens(prompt)
        actual_output = usage.get("output_tokens") or usage.get("completion_tokens") or max_output_tokens
        actual_estimated = estimate_cost_usd(model, int(actual_input), int(actual_output))
        reported_cost = usage.get("cost")
        if isinstance(reported_cost, (int, float)):
            total_reported += float(reported_cost)
        total_estimated += actual_estimated
        calls += 1
        results.append({
            "profile_id": task["profile_id"],
            "condition": task["condition"],
            "output": str(output_path),
            "usage": usage,
            "estimated_usd": actual_estimated,
            "reported_cost_usd": reported_cost,
        })
        time.sleep(0.2)

    summary = {
        "provider": provider,
        "model": model,
        "calls": calls,
        "estimated_usd": total_estimated,
        "reported_cost_usd": total_reported,
        "max_estimated_usd": max_estimated_usd,
        "results": results,
    }
    summary_stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    stamped_summary_path = args.task_run_dir / f"openai_generation_summary_{summary_stamp}.json"
    summary["summary_path"] = str(stamped_summary_path)
    stamped_summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    history_path = args.task_run_dir / "openai_generation_history.jsonl"
    with history_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False) + "\n")

    summary_path = args.task_run_dir / "openai_generation_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
