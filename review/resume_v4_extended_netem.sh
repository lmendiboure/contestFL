#!/usr/bin/env bash
# Compatibility entry point for existing campaign scripts.
exec bash "$(dirname "${BASH_SOURCE[0]}")/../scripts/historical/resume_network_v4.sh" "$@"
