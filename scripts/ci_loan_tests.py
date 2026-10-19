"""Balance complete loan test classes across independent ordinary Django runs."""

import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "apps.tenant_apps.loans.tests"
PROFILE = ROOT / "scripts/fixtures/loan_ci_timings.json"


def iter_cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from iter_cases(item)
        else:
            yield item


def test_ids(suite):
    result = Counter()
    for item in iter_cases(suite):
        identity = item.id()
        if identity.startswith("unittest.loader._FailedTest."):
            raise ValueError(f"Test discovery failed: {identity}") from getattr(
                item, "_exception", None
            )
        result[identity] += 1
    return result


def verify_coverage(complete, classes):
    combined = Counter()
    for occurrences in classes.values():
        combined.update(occurrences)
    if not complete or combined != complete:
        raise ValueError(
            "Class discovery must preserve every full-suite test occurrence"
        )


def balance(classes, seconds, shard_count):
    if not 1 <= shard_count <= len(classes):
        raise ValueError("Shard count must fit the discovered classes")
    if any(not math.isfinite(value) or value < 0 for value in seconds.values()):
        raise ValueError("Measured durations must be finite and non-negative")
    known = sorted(name for name in classes if name in seconds)
    known_count = sum(sum(classes[name].values()) for name in known)
    per_test = (
        math.fsum(seconds[name] for name in known) / known_count if known_count else 1.0
    )
    per_test = max(per_test, 0.001)
    costs = {
        name: max(seconds.get(name, per_test * sum(counts.values())), 0.001)
        for name, counts in classes.items()
    }
    shards = [[] for _ in range(shard_count)]
    totals = [0.0] * shard_count
    for name in sorted(classes, key=lambda name: (-costs[name], name)):
        index = min(range(shard_count), key=lambda index: (totals[index], index))
        shards[index].append(name)
        totals[index] += costs[name]
    return [sorted(shard) for shard in shards], totals


def verify_shards(complete, classes, shards):
    assigned = Counter(name for shard in shards for name in shard)
    if assigned != Counter({name: 1 for name in classes}):
        raise ValueError("Every discovered class must occur in exactly one shard")
    verify_coverage(complete, classes)


def discover(runner):
    suite = runner.build_suite([PACKAGE])
    complete = test_ids(suite)
    classes = {}
    for case in iter_cases(suite):
        label = type(case).__module__ + "." + type(case).__qualname__
        classes.setdefault(label, Counter())[case.id()] += 1
    verify_coverage(complete, classes)
    # Django deduplicates cases imported into several modules. Start with its
    # actual whole-package suite, then prove class-label reloads preserve it.
    if test_ids(runner.build_suite(sorted(classes))) != complete:
        raise ValueError("Class labels must reload the complete Django suite")
    return complete, classes


def verify_execution(runner, complete, classes, shards):
    verify_shards(complete, classes, shards)
    for labels in shards:
        expected = Counter()
        for label in labels:
            expected.update(classes[label])
        if test_ids(runner.build_suite(labels)) != expected:
            raise ValueError("A shard must execute exactly its assigned tests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", type=int)
    parser.add_argument("--shards", type=int, default=3)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if not args.plan_only and not (args.shard and 1 <= args.shard <= args.shards):
        parser.error("Choose a shard in 1..--shards, or --plan-only")
    sys.path.insert(0, str(ROOT))
    os.environ["DJANGO_SETTINGS_MODULE"] = "django_project.settings.test"
    import django

    django.setup()
    from django.conf import settings
    from django.test.utils import get_runner

    if not settings.DATABASES["default"]["NAME"].startswith("rokkad_ci"):
        parser.error("CI sharding requires an explicitly named rokkad_ci database")
    runner_class = get_runner(settings)
    complete, classes = discover(
        runner_class(verbosity=0, interactive=False, top_level=str(ROOT))
    )
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    shards, totals = balance(classes, profile["class_seconds"], args.shards)
    verify_execution(
        runner_class(verbosity=0, interactive=False, top_level=str(ROOT)),
        complete,
        classes,
        shards,
    )
    report = {
        "discovered_tests": sum(complete.values()),
        "coverage_sha256": hashlib.sha256(
            json.dumps(sorted(complete.items())).encode()
        ).hexdigest(),
        "profile_revision": profile["measured_revision"],
        "shards": [
            {
                "shard": index + 1,
                "tests": sum(sum(classes[name].values()) for name in labels),
                "estimated_test_seconds": round(totals[index], 3),
                "classes": len(labels),
            }
            for index, labels in enumerate(shards)
        ],
    }
    if args.plan_only:
        report["assignments"] = shards
    print("LOAN_SHARD_PLAN " + json.dumps(report, sort_keys=True), flush=True)
    if args.plan_only:
        return 0
    runner = runner_class(
        verbosity=2, interactive=False, top_level=str(ROOT), timing=True, durations=0
    )
    return bool(runner.run_tests(shards[args.shard - 1]))


if __name__ == "__main__":
    raise SystemExit(main())
