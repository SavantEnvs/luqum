#!/usr/bin/python3
"""run_tests.py — RUN luqum's own pytest suite and print a parseable summary.

Invoked via the `/mayhem/luqum-tests` ELF launcher (NOT directly), so the verify-repo
sabotage oracle can neuter the launcher and prove the test oracle is behavioral.

It runs luqum's real known-answer suite (tests/test_parser.py asserts the AST produced by
luqum.parser.parser.parse(...) for hundreds of Lucene query strings; tests/test_tree.py,
test_pretty.py, test_visitor.py, test_utils.py, test_naming.py, test_headtail.py … assert
exact tree/output values), writes a JUnit XML, parses the counts, and prints one line:

    RUNTESTS tests=<n> passed=<p> failed=<f> skipped=<s>

Exit 0 iff failed == 0. mayhem/test.sh parses that line into a CTRF report.

The Elasticsearch sub-suite (tests/test_elasticsearch) needs elasticsearch_dsl + a live ES
node, so it is excluded; the parser/AST tests that exercise the FUZZED code path are kept.
luqum's pyproject addopts (--doctest-modules / --cov) are overridden (-o addopts=) so the
oracle does not require pytest-cov or importing the ES-only modules.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

import pytest

XML = "/tmp/luqum-junit.xml"
TESTS_DIR = "/mayhem/tests"


def main() -> int:
    pytest.main([
        "-q",
        "-p", "no:cacheprovider",
        "-o", "addopts=",                 # drop luqum's --doctest-modules / --cov defaults
        "--ignore", f"{TESTS_DIR}/test_elasticsearch",   # needs elasticsearch_dsl + live ES
        TESTS_DIR,
        "--junitxml", XML,
    ])

    root = ET.parse(XML).getroot()
    suites = root.findall("testsuite") or ([root] if root.tag == "testsuite" else [])
    if not suites:
        print("RUNTESTS tests=0 passed=0 failed=1 skipped=0")
        return 1

    tests = failed = skipped = 0
    for s in suites:
        tests += int(s.get("tests", 0))
        failed += int(s.get("failures", 0)) + int(s.get("errors", 0))
        skipped += int(s.get("skipped", 0))
    passed = tests - failed - skipped

    print(f"RUNTESTS tests={tests} passed={passed} failed={failed} skipped={skipped}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
