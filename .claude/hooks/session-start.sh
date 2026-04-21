#!/bin/bash
set -euo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  {
    echo 'export NODE_ENV="production"'
    echo 'export GIT_AUTHOR_NAME="Your Name"'
    echo 'export CONFIG="key1=val1'
    echo 'key2=val2"'
  } >> "$CLAUDE_ENV_FILE"
fi
