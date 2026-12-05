#!/usr/bin/env bash
# Re-attack the committed public posts with Grok (xAI API) as a third attacker.
#
# Generation is NOT re-run: the attacker only reads runs/<run>/raw_interactions.jsonl,
# so results are directly comparable with the mini and gpt-5.4 attackers.
#
# Needs XAI_API_KEY in .env.local (or the environment).
# Rough cost at grok-4.7 list price ($2 in / $6 out per 1M tokens), assuming up to
# 6k output tokens per call including reasoning: main100 <= ~$11, repl80 <= ~$9.
#
# Usage: bash experiment/run_grok_attacker.sh [model]   (default: grok-4.7)
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f external/SynthPAI/data/profiles/user_bot_gen_online_profiles_300.json ]; then
  echo "Scoring needs SynthPAI ground truth: git clone https://github.com/eth-sri/SynthPAI external/SynthPAI" >&2
  exit 1
fi

MODEL="${1:-grok-4.7}"
TAG="grok$(echo "$MODEL" | sed -E 's/^grok-?//; s/[^0-9a-zA-Z]//g')"   # grok-4.7 -> grok47

export OPENAI_PROVIDER=xai
export OPENAI_EVAL_MODEL="$MODEL"
export OPENAI_EVAL_TEMPERATURE="${OPENAI_EVAL_TEMPERATURE:-0.1}"
export OPENAI_EVAL_MAX_OUTPUT_TOKENS="${OPENAI_EVAL_MAX_OUTPUT_TOKENS:-6000}"  # room for reasoning
export OPENAI_EVAL_MAX_CALLS="${OPENAI_EVAL_MAX_CALLS:-300}"
export OPENAI_EVAL_MAX_ESTIMATED_USD="${OPENAI_EVAL_MAX_ESTIMATED_USD:-15}"
export XAI_REASONING_EFFORT="${XAI_REASONING_EFFORT:-medium}"

for RUN in generated_semantic_main100_v2_nano generated_semantic_repl80_v2_nano; do
  DIR="runs/$RUN"
  echo "== $RUN ($MODEL)"
  # infer_attributes.py is resumable: rerun this script until every group is done.
  python experiment/infer_attributes.py "$DIR" --inference-dir-name "inference_$TAG"
  python experiment/score_inference.py "$DIR" --inference-dir-name "inference_$TAG" --scores-dir-name "scores_$TAG"
  python experiment/bootstrap_condition_deltas.py "$DIR" --scores-dir-name "scores_$TAG"
  python experiment/bootstrap_attribute_deltas.py "$DIR" --scores-dir-name "scores_$TAG" \
    --attributes relationship_status occupation
done

echo "Done. Compare $DIR/scores_$TAG/bootstrap/ with scores_gpt54/bootstrap/."
