#!/bin/bash
set -euo pipefail

# Only run in Claude Code cloud sessions
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

cd "$CLAUDE_PROJECT_DIR"

# Project dependencies
npm install --no-audit --no-fund

# agent-browser CLI (uses the pre-installed Chromium instead of downloading one)
AGENT_BROWSER_VERSION="0.39.2"
if ! agent-browser --version 2>/dev/null | grep -q "$AGENT_BROWSER_VERSION"; then
  npm install -g "agent-browser@${AGENT_BROWSER_VERSION}" --no-audit --no-fund
fi

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  echo 'export AGENT_BROWSER_EXECUTABLE_PATH=/opt/pw-browsers/chromium' >> "$CLAUDE_ENV_FILE"
fi

# ECC plugin (https://github.com/affaan-m/ECC), installed at user scope.
# Failures are non-fatal so a network hiccup never blocks the session.
if command -v claude >/dev/null 2>&1; then
  if ! claude plugin marketplace list 2>/dev/null | grep -q 'ecc'; then
    claude plugin marketplace add https://github.com/affaan-m/ECC >/dev/null 2>&1 || true
  fi
  if ! claude plugin list 2>/dev/null | grep -q 'ecc@ecc'; then
    claude plugin install ecc@ecc --scope user >/dev/null 2>&1 || true
  fi
fi

# Scrapling (https://github.com/D4Vinci/Scrapling) with its fetchers.
# patchright needs its own Chromium build; it is added next to the pre-installed ones.
# Failures are non-fatal so a network hiccup never blocks the session.
SCRAPLING_VERSION="0.5.1"
if ! pip show scrapling 2>/dev/null | grep -q "^Version: ${SCRAPLING_VERSION}$"; then
  pip install -q "scrapling[fetchers]==${SCRAPLING_VERSION}" >/dev/null 2>&1 || true
fi
if command -v scrapling >/dev/null 2>&1; then
  python3 -m patchright install chromium >/dev/null 2>&1 || true
fi

# x-post-reader skill (https://github.com/escape9th/x-post-reader), pinned commit.
# Reads public X/Twitter posts via FxEmbed mirrors; no login or API key.
# Failures are non-fatal so a network hiccup never blocks the session.
XPR_COMMIT="ff67d14ada6bc906640520a9d5de93a2c8cc18d8"
XPR_DIR="$HOME/.claude/skills/x-post-reader"
if [ ! -f "$XPR_DIR/SKILL.md" ]; then
  XPR_TMP=$(mktemp -d)
  if git clone -q https://github.com/escape9th/x-post-reader "$XPR_TMP/src" >/dev/null 2>&1 \
     && git -C "$XPR_TMP/src" checkout -q "$XPR_COMMIT" >/dev/null 2>&1; then
    mkdir -p "$HOME/.claude/skills"
    rm -rf "$XPR_TMP/src/.git"
    cp -r "$XPR_TMP/src" "$XPR_DIR"
  fi
  rm -rf "$XPR_TMP"
fi
