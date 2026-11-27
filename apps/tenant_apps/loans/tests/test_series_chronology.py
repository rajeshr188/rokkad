from django.test import SimpleTestCase

from apps.tenant_apps.loans.selectors.series_chronology import (
    _number_from_current_format,
)


class SeriesChronologyFormatTests(SimpleTestCase):
    def test_legacy_live_width_is_minimum_padding(self):
        for reference, prefix, width, expected in (
            ("JCL-0009", "JCL-", 4, 9),
            ("JCL-10000", "JCL-", 4, 10000),
            ("0009", "", 4, 9),
            ("JCL-9", "JCL-", 4, None),
            ("JCL-00009", "JCL-", 4, None),
            ("JCL-0000", "JCL-", 4, None),
            ("JCL-௦௦௦௯", "JCL-", 4, None),
            ("OTHER-0009", "JCL-", 4, None),
        ):
            with self.subTest(reference=reference, prefix=prefix):
                self.assertEqual(
                    _number_from_current_format(reference, prefix, width), expected
                )
