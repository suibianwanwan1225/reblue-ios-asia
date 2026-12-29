#!/usr/bin/env bash
set -euo pipefail
exec bash "$(dirname "$0")/../../tools/ios/build.sh" check
