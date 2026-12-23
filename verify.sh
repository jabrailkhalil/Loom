#!/usr/bin/env bash
set -euo pipefail
proof=$PWD
cd source
test "$GITHUB_ACTIONS" = true
test "$PWD" = "$GITHUB_WORKSPACE/source"
git diff --exit-code
trap 'git restore --worktree -- .' EXIT
run_tests() {
  local kind=$1 pattern=$2
  if [[ "$kind" == desktop ]]; then
    swift test --package-path Devkit/desktop --filter "$pattern"
  else
    swift test --filter "$pattern"
  fi
}
positive() {
  run_tests "$1" "$2" 2>&1 | tee "$RUNNER_TEMP/positive.log"
  grep -Eq 'Executed [1-9][0-9]* tests?, with 0 failures' "$RUNNER_TEMP/positive.log"
  grep -Eq "Test Case .*($3).*passed" "$RUNNER_TEMP/positive.log"
}
negative() {
  local log="$RUNNER_TEMP/negative.log"
  if run_tests "$1" "$2" 2>&1 | tee "$log"; then
    echo "Expected the new test to fail on the base"
    exit 1
  fi
  grep -Eq "Test Case .*($3).*failed" "$log"
  grep -Eq 'error: .*XCTAssert' "$log"
}
verify() {
  local name=$1 kind=$2 suite=$3 test=$4
  echo "Testing $name on $(git rev-parse HEAD)"
  git diff --exit-code
  git apply "$proof/$name.tests.patch"
  if [[ -s "$proof/$name.seam.patch" ]]; then git apply "$proof/$name.seam.patch"; fi
  negative "$kind" "$test" "$test"
  if [[ -s "$proof/$name.seam.patch" ]]; then git apply -R "$proof/$name.seam.patch"; fi
  git apply "$proof/$name.source.patch"
  cat "$proof/$name.source.patch" "$proof/$name.tests.patch" | bash scripts/unsafe-diff.sh -
  positive "$kind" "$suite" "$test"
  git apply -R "$proof/$name.source.patch"
  git apply -R "$proof/$name.tests.patch"
  git diff --exit-code
}
case "$1" in
  core)
    positive core TextDirectionTests testTheFirstLetterOrMarkDecides
    verify editor core 'TextDirectionTests|ParagraphTests' testEditingLinesStartNewParagraphsAtHardBreaks
    ;;
  desktop)
    positive desktop FieldTests.testAParagraphStartsAtTheEdge testAParagraphStartsAtTheEdge
    verify editor desktop FieldTests testEditingBlockFollowsHardBreaks
    ;;
  access)
    positive desktop AccessTests test
    verify access desktop AccessTests testAccessKitClipsPartialFrames
    ;;
  geometry)
    positive core PortableGeometryTests testAffineCompositionAndBounds
    git apply "$proof/geometry.tests.patch"
    log="$RUNNER_TEMP/bridge-baseline.log"
    if run_tests core "$2" 2>&1 | tee "$log"; then exit 1; fi
    grep -E 'PortableGeometryTests.swift:[0-9]+:[0-9]+: error: .*([Gg]eometry|LoomPoint|cgPoint|CGPoint|LoomRect|cgRect|CGRect|CGSize|cgSize)' "$log"
    git apply "$proof/geometry.source.patch"
    cat "$proof/geometry.source.patch" "$proof/geometry.tests.patch" | bash scripts/unsafe-diff.sh -
    positive core "$2" "$3"
    ;;
esac
