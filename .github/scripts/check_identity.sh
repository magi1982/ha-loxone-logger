#!/usr/bin/env bash
# Blocks commits whose author or committer is not a public project identity.
# Usage: check_identity.sh <git revision range>   (for example: abc123..def456)
# Only the given range is checked, so older commits never fail the check.
set -euo pipefail

range="${1:?revision range missing}"
allowed_names='^(magibuilds|magi1982|Claude|GitHub|dependabot\[bot\]|github-actions\[bot\])$'
allowed_mails='(@users\.noreply\.github\.com|^noreply@anthropic\.com|^noreply@github\.com)$'

bad=0
while IFS=$'\t' read -r sha an ae cn ce; do
  for pair in "author:$an:$ae" "committer:$cn:$ce"; do
    role="${pair%%:*}"; rest="${pair#*:}"; name="${rest%%:*}"; mail="${rest#*:}"
    if ! [[ "$name" =~ $allowed_names ]] || ! [[ "$mail" =~ $allowed_mails ]]; then
      # Do not print the name or the mail: they can be private.
      echo "::error::Commit ${sha:0:12}: the ${role} is not a public project identity."
      bad=1
    fi
  done
done < <(git log --format='%H%x09%an%x09%ae%x09%cn%x09%ce' "$range")

if [ "$bad" -ne 0 ]; then
  echo "Set your Git identity: git config --global user.name magibuilds"
  echo "and use your GitHub noreply mail as user.email. Then rewrite the commits."
  exit 1
fi
echo "All commits use a public project identity."
