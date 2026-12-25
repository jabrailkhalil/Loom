from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
DESKTOP = APP / "Devkit/desktop"
TESTS = Path("Devkit/desktop/Tests/LoomDesktopTests")
NEW = TESTS / "SearchIMETests.swift"
ORIGINAL = ("SearchFieldTests", "FieldTests", "TextDragTests")
REGRESSION = "SearchIMETests.testCaretAndHitTestingFollowTheSearchPrompt"
EQUIVALENCE = "SearchIMETests.testEquivalentTextHasTheSameCaretAtTheSameFocusTime"


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=APP, text=True).strip()


def apply(patch, expected):
    git("apply", "--index", "--whitespace=error", ROOT / patch)
    changed = set(git("diff", "--cached", "--name-only", "--no-renames").splitlines())
    require(changed == set(map(str, expected)), "Unexpected patch scope")


def tests(pattern, expected, *, red=False):
    result = subprocess.run(
        ["swift", "test", "--filter", r"^LoomDesktopTests\." + pattern],
        cwd=DESKTOP, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    log = result.stdout
    print(log, flush=True)
    finished = re.findall(r"Test Case '(?:LoomDesktopTests\.)?([\w.]+)' (passed|failed|skipped)\b", log)
    status = "failed" if red else "passed"
    require(sorted(finished) == sorted((name, status) for name in expected), "Unexpected XCTest results")
    if red:
        require(result.returncode == 1, "Expected XCTest's failure exit code")
        lines = (APP / NEW).read_text().splitlines()
        markers = ("beforePaint.minX", "screen.index(", "reported.minX", "field.edit.selection,")
        allowed = [next(i for i, text in enumerate(lines, 1) if "XCTAssertEqual(" + m in text) for m in markers]
        diagnostic = (r"(?:.*/)?SearchIMETests\.swift:(\d+)(?::\d+)?: error: (?:LoomDesktopTests\.)?"
                      + re.escape(REGRESSION) + r"\s*:\s*XCTAssertEqual failed\b.*")
        failures = []
        for line in log.splitlines():
            if re.search(r"\berror:|fatal error|unexpected signal|exited with signal|segmentation fault", line, re.I):
                match = re.fullmatch(diagnostic, line)
                require(match and int(match[1]) in allowed, "Unexpected failure during regression test")
                failures.append(int(match[1]))
        require(set(allowed[:2]) <= set(failures), "Missing caret or hit-testing assertion")
        counts = re.findall(r"Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)", log)
        require(counts and set(counts) == {("1", str(len(failures)), "0")}, "Unexpected XCTest summary")
    else:
        result.check_returncode()


def main():
    git("diff", "--exit-code", "HEAD")
    require(not (APP / NEW).exists(), "Regression already present")
    original = {
        suite + "." + method
        for suite in ORIGINAL
        for method in re.findall(r"^\s*func (test\w+)\(\)", (APP / TESTS / (suite + ".swift")).read_text(), re.M)
    }
    require(all(any(name.startswith(s + ".") for name in original) for s in ORIGINAL), "Missing original tests")
    tests("(" + "|".join(ORIGINAL) + ")/", original)

    apply("negative.patch", [NEW])
    source = (APP / NEW).read_bytes()
    tests(REGRESSION.replace(".", "/") + "$", {REGRESSION}, red=True)
    git("apply", "--reverse", "--index", ROOT / "negative.patch")
    git("diff", "--exit-code", "HEAD")
    apply("candidate.patch", [NEW, "Sources/LoomUI/Renderer/Screen.swift", "Sources/LoomUI/Renderer/Search.swift",
                              "Devkit/desktop/Tests/ime/check.py"])
    require((APP / NEW).read_bytes() == source, "Regression changed between runs")
    tests("(" + "|".join((*ORIGINAL, "SearchIMETests")) + ")/", original | {REGRESSION, EQUIVALENCE})

    subprocess.run(["swift", "build", "--product", "LoomDesktop"], cwd=DESKTOP, check=True)
    products = Path(subprocess.check_output(["swift", "build", "--show-bin-path"], cwd=DESKTOP, text=True).strip())
    (products / "demo").symlink_to(DESKTOP / "demo", target_is_directory=True)
    subprocess.run(["python3", "-I", "-B", "Tests/ime/check.py", "replay", products], cwd=DESKTOP, check=True)


if __name__ == "__main__":
    main()
