#!/usr/bin/env bash
# Send a Discord alert for any failed monitor job, and mention the on-call user.
# Integrity details come from out/alert.txt when that file is non-empty.
# Other failures (for example, opening the baseline PR) are reported from step outcomes.
set -euo pipefail

alert_user="802020984097734656"
run_url="${GITHUB_SERVER_URL:-https://github.com}/${GITHUB_REPOSITORY:-gpBlockchain/ckb-release-monitor}/actions/runs/${GITHUB_RUN_ID:-unknown}"

failed=()
add_failure() {
  local name="$1" outcome="$2"
  if [ "$outcome" = "failure" ]; then
    failed+=("$name")
  fi
}
add_failure "Verify releases" "${CHECK_OUTCOME:-}"
add_failure "Verify Docker Hub images" "${DOCKER_OUTCOME:-}"
add_failure "Check for baseline candidates" "${BASELINE_OUTCOME:-}"
add_failure "Open PR for new baselines" "${PR_OUTCOME:-}"

details=""
if [ -s out/alert.txt ]; then
  details="$(tr '\n' ' ' < out/alert.txt)"
fi

if [ "${#failed[@]}" -gt 0 ]; then
  steps="$(IFS=', '; echo "${failed[*]}")"
else
  steps="unknown step"
fi

content="<@${alert_user}> ⚠️ CKB release monitor failed: ${steps}."
if [ -n "$details" ]; then
  content="${content} ${details}"
fi
content="${content} ${run_url}"

payload="$(jq -n --arg c "$content" --arg u "$alert_user" \
  '{content:$c, allowed_mentions:{parse:[], users:[$u]}}')"

if [ "${NOTIFY_DRY_RUN:-}" = "1" ]; then
  printf '%s\n' "$payload"
  exit 0
fi

if [ -z "${DISCORD_WEBHOOK:-}" ]; then
  echo "DISCORD_WEBHOOK not set; skipping Discord"
  exit 0
fi

curl -fsS -H 'Content-Type: application/json' -d "$payload" "$DISCORD_WEBHOOK"
