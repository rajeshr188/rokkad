"""No test omission, balanced routing and conservative admission of new modules."""

from collections import Counter
import math
import os
import subprocess
import sys
import unittest

from scripts.ci_loan_tests import (
    balance,
    test_ids,
    verify_coverage,
    verify_execution,
    verify_shards,
)


class LoanShardTests(unittest.TestCase):
    def test_new_class_estimates_agree_across_independent_processes(self):
        code = """
import json
from collections import Counter
from scripts.ci_loan_tests import balance
classes = {name: Counter({name: 1}) for name in ('alpha','beta','gamma','delta','new')}
print(json.dumps(balance(classes, {'alpha': 1e15, 'beta': .1, 'gamma': .1, 'delta': .1}, 3)))
"""
        plans = [
            subprocess.check_output(
                [sys.executable, "-c", code],
                env={**os.environ, "PYTHONHASHSEED": str(seed)},
            )
            for seed in (0, 1, 2)
        ]
        self.assertEqual(plans[0], plans[1])
        self.assertEqual(plans[1], plans[2])

    def test_balancing_is_deterministic_and_does_not_drop_new_modules(self):
        modules = {
            name: Counter({name + ".case": 1}) for name in ("a", "b", "c", "d", "new")
        }
        seconds = {"a": 90, "b": 60, "c": 30, "d": 20}
        plan, totals = balance(modules, seconds, 3)
        other, _ = balance(dict(reversed(list(modules.items()))), seconds, 3)
        self.assertEqual(plan, other)
        self.assertEqual(
            Counter(name for shard in plan for name in shard), Counter(modules.keys())
        )
        self.assertLessEqual(max(totals) - min(totals), 30)

    def test_coverage_checks_occurrences_including_repeated_inherited_tests(self):
        expected = Counter({"shared.case": 2, "unique.case": 1})
        modules = {
            "a": Counter({"shared.case": 1}),
            "b": Counter({"shared.case": 1, "unique.case": 1}),
        }
        verify_coverage(expected, modules)
        for invalid in [{"a": modules["a"]}, {**modules, "extra": modules["a"]}]:
            with self.assertRaises(ValueError):
                verify_coverage(expected, invalid)
        with self.assertRaises(ValueError):
            verify_coverage(Counter(), {})

    def test_repeated_case_identity_is_counted(self):
        class Example(unittest.TestCase):
            def runTest(self):
                pass

        case = Example()
        self.assertEqual(
            test_ids(unittest.TestSuite([case, unittest.TestSuite([case])])),
            Counter({case.id(): 2}),
        )

    def test_missing_or_duplicated_shard_modules_are_refused(self):
        modules = {"a": Counter({"first": 1}), "b": Counter({"second": 1})}
        complete = Counter({"first": 1, "second": 1})
        verify_shards(complete, modules, [["a"], ["b"]])
        for invalid in ([["a"]], [["a", "b"], ["b"]], [["a", "b", "unknown"]]):
            with self.assertRaises(ValueError):
                verify_shards(complete, modules, invalid)

    def test_invalid_costs_and_shard_counts_fail(self):
        modules = {"a": Counter({"case": 1})}
        for value in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                balance(modules, {"a": value}, 1)
        for count in (0, 2):
            with self.assertRaises(ValueError):
                balance(modules, {}, count)

    def test_discovery_failure_cannot_be_accepted_as_a_test(self):
        failed = unittest.TestLoader().loadTestsFromName("no_such_ci_module_20261020")
        with self.assertRaises(ValueError):
            test_ids(failed)

    def test_actual_label_reload_must_match_the_assigned_cases(self):
        def first():
            pass

        def second():
            pass

        a = unittest.FunctionTestCase(first)
        b = unittest.FunctionTestCase(second)
        classes = {"a": Counter({a.id(): 1}), "b": Counter({b.id(): 1})}
        complete = classes["a"] + classes["b"]

        class Runner:
            def build_suite(self, labels):
                return unittest.TestSuite(a if label == "a" else b for label in labels)

        verify_execution(Runner(), complete, classes, [["a"], ["b"]])

        class BrokenRunner:
            def build_suite(self, labels):
                return unittest.TestSuite([a, b])

        with self.assertRaises(ValueError):
            verify_execution(BrokenRunner(), complete, classes, [["a"], ["b"]])


if __name__ == "__main__":
    unittest.main()
