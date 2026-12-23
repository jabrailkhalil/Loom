#!/usr/bin/env bash
set -euo pipefail
proof=$PWD
cd source
test "$GITHUB_ACTIONS" = true
test "$PWD" = "$GITHUB_WORKSPACE/source"
test "$(git rev-parse HEAD)" = 0d4118687bcb5d0c1a9a3cb7d2be8dcfd2d02257
git diff --exit-code
trap 'git restore --worktree -- .' EXIT
name=$1
suite=$2
expect=$3
git apply --whitespace=error-all "$proof/$name-tests.patch"
old="$RUNNER_TEMP/$name-before.log"
new="$RUNNER_TEMP/$name-after.log"
if swift test --filter "$suite" 2>&1 | tee "$old"; then
  echo "The proposed regression did not reproduce on the base."
  exit 1
fi
grep -E "Test Case .*\b$expect\b.*failed" "$old"
grep -E 'error: .*XCTAssert' "$old"
if grep -E 'Test Case .*failed' "$old" | grep -v "$expect"; then exit 1; fi
if [[ $# -eq 4 ]]; then grep -E "Test Case .*$4.*passed" "$old"; fi
git apply --whitespace=error-all "$proof/$name-source.patch"
git diff --check
swift test --filter "$suite" 2>&1 | tee "$new"
grep -E "Test Case .*\b$expect\b.*passed" "$new"
grep -E 'Executed [1-9][0-9]* tests?, with 0 failures' "$new"
if [[ $# -eq 4 ]]; then grep -E "Test Case .*$4.*passed" "$new"; fi
