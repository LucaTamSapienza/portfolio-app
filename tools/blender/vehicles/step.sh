#!/bin/zsh
# one heavy step with a hard time limit, printing only what matters
perl -e 'alarm 85; exec @ARGV' "$@" 2>&1 | grep -E '^(BAKED|Trace|  File|[A-Za-z]*Error|Error)' || true
