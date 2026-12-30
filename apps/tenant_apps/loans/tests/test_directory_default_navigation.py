"""All-status return links must preserve their explicit empty status."""

from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse

from apps.tenant_apps.loans.web.counter_navigation import (
    counter_return,
    with_counter_return,
)


class DirectoryDefaultNavigationTests(SimpleTestCase):
    def test_all_statuses_survives_opening_and_returning_from_a_loan(self):
        origin = reverse("workspace_loans:pawn_loan_list", args=["counter"])
        origin += "?state=&q=ring&page=2"
        request = RequestFactory().get(origin)
        request.workspace = SimpleNamespace(slug="counter")
        self.assertEqual(counter_return(request, from_page=True), origin)

        detail = reverse("workspace_loans:pawn_loan_detail", args=["counter", 8])
        link = with_counter_return(detail, request, from_page=True)
        target = parse_qs(urlsplit(link).query)["return_to"][0]
        returning = RequestFactory().get(detail, {"return_to": target})
        returning.workspace = request.workspace
        self.assertEqual(counter_return(returning), origin)

    def test_repeated_links_share_only_the_same_request_workspace_and_search(self):
        from apps.tenant_apps.loans.web import counter_navigation

        origin = reverse("workspace_loans:pawn_loan_list", args=["counter"])
        request = RequestFactory().get(origin + "?q=ring&export=xlsx")
        request.workspace = SimpleNamespace(slug="counter")
        with patch.object(
            counter_navigation,
            "_validated_return",
            wraps=counter_navigation._validated_return,
        ) as validate:
            for _ in range(3):
                self.assertEqual(
                    counter_return(request, from_page=True), origin + "?q=ring"
                )
            self.assertEqual(validate.call_count, 1)
            request.META["QUERY_STRING"] = "q=changed"
            self.assertEqual(
                counter_return(request, from_page=True), origin + "?q=changed"
            )
            request.workspace = SimpleNamespace(slug="other")
            self.assertEqual(counter_return(request, from_page=True), "")
            self.assertEqual(validate.call_count, 3)

    def test_empty_other_filters_and_export_controls_are_still_removed(self):
        origin = reverse("workspace_loans:pawn_loan_list", args=["counter"])
        request = RequestFactory().get(origin + "?state=&q=&borrower=&export=xlsx")
        request.workspace = SimpleNamespace(slug="counter")
        self.assertEqual(counter_return(request, from_page=True), origin + "?state=")
