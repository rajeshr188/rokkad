from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import DatabaseError, transaction
from django.urls import reverse
from django.utils import timezone
from apps.tenant_apps.loans.tests.test_release_batches import ReleaseBatchFixture
from apps.tenant_apps.party.models import Communication, PartyContactMethod
from apps.tenant_apps.party.services.communications import message


class ContactTests(ReleaseBatchFixture):
    def setUp(self):
        super().setUp()
        self.loan = self.loans[0]
        self.party = self.loan.borrower
        self.contact = PartyContactMethod.objects.create(
            party=self.party, contact_type="MOBILE", value="+919876543210"
        )
        self.url = reverse(
            "workspace_party:conversation", args=[self.tenant.slug, self.party.pk]
        )

    def send(self, action, **data):
        if "token" not in data:
            data["token"] = self.client.get(self.url, data).context["token"]
        response = self.client.post(
            self.url, dict(action=action, **data), HTTP_HX_TARGET="contact-body"
        )
        self.assertEqual(response.status_code, 200)
        return response.context

    def test_handover(self):
        self.assertTrue(self.send("start", recipient="yes")["error"])
        self.assertTrue(self.send("grant", permission="yes")["allowed"])
        token = self.client.get(self.url).context["token"]
        opened = self.send("start", recipient="yes", token=token)
        self.assertTrue(opened["launch"].startswith("https://wa.me/919876543210?text="))
        self.assertTrue(self.send("start", recipient="yes", token=token)["error"])
        self.assertTrue(self.send("start", recipient="yes")["error"])
        self.assertIsNone(opened["recent"])
        self.assertTrue(self.send("resolve", outcome="sent")["saved"])
        self.assertTrue(self.send("start", recipient="yes")["error"])
        self.assertTrue(self.send("start", recipient="yes", confirm="yes")["pending"])
        self.assertTrue(self.send("resolve", outcome="cancel")["saved"])
        self.assertFalse(self.send("withdraw")["allowed"])
        self.assertTrue(self.send("start", recipient="yes", confirm="yes")["error"])

    def test_profile_uses_latest_follow_up_state(self):
        url = reverse(
            "workspace_slug_party_detail", args=[self.tenant.slug, self.party.pk]
        )
        for days in (1, 3):
            due = timezone.localdate() + timedelta(days=days)
            self.assertTrue(self.send("schedule", follow_up=due)["saved"])
            profile = self.client.get(url)
            self.assertContains(profile, "Next follow-up")
            self.assertContains(profile, f'datetime="{due.isoformat()}"')
        self.assertTrue(self.send("done")["saved"])
        self.assertNotContains(self.client.get(url), "Next follow-up")

    def test_call_and_dates(self):
        today = timezone.localdate()
        self.assertEqual(self.send("start", mode="call")["launch"], "tel:+919876543210")
        self.assertTrue(
            self.send("resolve", outcome="missed", follow_up=today)["saved"]
        )
        url = reverse("party:party_list")

        def filtered(key):
            return [
                p.pk
                for p in self.client.get(
                    url, {"communication": key, "sort": "active"}
                ).context["page_obj"]
            ]

        self.assertEqual(filtered("due"), [self.party.pk])
        self.assertIn(self.party.pk, filtered("never"))
        self.assertIn(self.party.pk, filtered("quiet"))
        self.assertTrue(
            self.send("schedule", follow_up=today + timedelta(days=1))["saved"]
        )
        self.assertEqual(filtered("due"), [])
        self.assertTrue(self.send("done")["saved"])
        self.assertTrue(
            self.send(
                "record",
                mode="record",
                channel="visit",
                outcome="visit",
                note="Visitor",
            )["saved"]
        )
        self.assertNotIn(self.party.pk, filtered("quiet"))
        detail = reverse(
            "workspace_slug_party_detail", args=[self.tenant.slug, self.party.pk]
        )
        self.assertContains(self.client.get(detail), "Visitor")

    def test_phone_evidence(self):
        self.send("grant", permission="yes")
        with self.assertRaises(DatabaseError), transaction.atomic():
            Communication.objects.filter(party=self.party).update(outcome="sent")
        self.contact.value = "+919876543211"
        self.contact.save()
        self.assertFalse(self.client.get(self.url).context["allowed"])
        self.client.force_login(
            get_user_model().objects.create_user(username="outsider")
        )
        self.assertIn(self.client.get(self.url).status_code, (302, 403, 404))

    def test_shared_phone_and_stop(self):
        from apps.tenant_apps.party.services.phone_verification import (
            receive_customer_stop,
        )

        self.send("grant", permission="yes")
        PartyContactMethod.objects.create(
            party=self.loans[1].borrower, contact_type="PHONE", value="98765 43210"
        )
        context = self.client.get(self.url, {"purpose": "status"}).context
        self.assertTrue(context["shared"])
        self.assertFalse(context["draft"])
        self.assertTrue(self.send("start", recipient="yes")["error"])
        receive_customer_stop(
            workspace_id=self.tenant.pk,
            sender_phone=self.contact.value,
            message_id="test-optout",
        )
        self.assertFalse(self.client.get(self.url).context["allowed"])

    def test_member_is_denied(self):
        from apps.orgs.models import Membership, Role

        user = get_user_model().objects.create_user(username="viewer-contact")
        Membership.objects.create(
            user=user,
            company=self.tenant,
            role=Role.objects.get_or_create(name="Viewer")[0],
        )
        self.client.force_login(user)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(
            self.client.post(self.url, {"action": "grant"}).status_code, 403
        )
        self.assertNotContains(self.client.get(reverse("party:party_list")), self.url)

    def test_rls_and_retention(self):
        from uuid import uuid4
        from django.db import connection
        from apps.orgs.models import Company
        from apps.tenancy.context import without_workspace_context, workspace_context

        other = Company.objects.create(
            name="Other",
            schema_name="contact-other",
            owner=self.owner,
            creator=self.owner,
        )
        self.send("grant", permission="yes")
        role = connection.ops.quote_name("contact_test_" + uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {role}")
            self.assertTrue(Communication.objects.filter(party=self.party).exists())
            with self.assertRaises(DatabaseError), transaction.atomic():
                Communication.objects.filter(party=self.party).update(outcome="sent")
            with without_workspace_context(), workspace_context(other.pk):
                self.assertFalse(Communication.objects.exists())
                with self.assertRaises(DatabaseError), transaction.atomic():
                    Communication.objects.create(
                        workspace=other,
                        party=self.party,
                        actor=self.owner,
                        request_id=uuid4(),
                        channel="visit",
                        outcome="spoke",
                    )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")

    def test_retained_number_and_stale_preview(self):
        from django.core.exceptions import ValidationError
        from apps.tenant_apps.party.services.contact_details import delete_contact

        self.send("grant", permission="yes")
        with self.assertRaises(ValidationError):
            delete_contact(
                party=self.party, contact_id=self.contact.pk, actor=self.owner
            )
        token = self.client.get(self.url).context["token"]
        self.assertTrue(
            self.send("start", token=token, purpose="status", recipient="yes")["error"]
        )
        self.assertFalse(Communication.objects.filter(outcome="pending").exists())
        self.assertTrue(self.send("schedule", follow_up="2000-01-01")["error"])
        self.assertTrue(
            self.send("record", mode="record", channel="visit", outcome="missed")[
                "error"
            ]
        )

    def test_consolidated_update_and_maturity_boundaries(self):
        from types import SimpleNamespace
        from apps.tenant_apps.loans.selectors.borrower_maturity import Maturity

        today = timezone.localdate()
        summary = Maturity()
        for offset in (-65, -12, 0, 30, 31):
            summary.include(
                SimpleNamespace(
                    total=500,
                    maturity=today + timedelta(days=offset),
                    overdue=offset < 0,
                ),
                today,
            )
        self.assertEqual(
            (
                summary.active,
                summary.overdue,
                summary.longest,
                summary.upcoming,
                summary.other,
            ),
            (5, 2, 65, 2, 1),
        )
        for language in ("en", "ta"):
            draft = message(
                self.tenant, None, "summary", language, summary=summary, loans={}
            )
            self.assertNotRegex(draft.lower(), r"interest|rate|வட்டி|விகித|%|₹")
            if language == "en":
                self.assertIn("Active loans: 5", draft)
                self.assertIn("Past due: 2", draft)
                self.assertIn("within 30 days: 2", draft)
            else:
                self.assertIn("நடப்புக் கடன்கள்: 5", draft)
        summary.include(None, today)
        draft = message(self.tenant, None, "summary", "en", summary=summary, loans={})
        self.assertIn("Active loans: 6", draft)
        self.assertNotIn("Past due", draft)
        self.assertNotIn("Next due", draft)

    def test_directory_overdue_and_preview_agree(self):
        from unittest.mock import patch

        listing = reverse("party:party_list")
        today = timezone.localdate()
        self.assertEqual(
            self.client.get(listing, {"overdue": "1"})
            .context["page_obj"]
            .paginator.count,
            0,
        )
        self.assertIn("Due date:", self.client.get(self.url).context["draft"])
        with patch(
            "django.utils.timezone.localdate", return_value=today + timedelta(days=180)
        ):
            for sort in ("overdue", "longest"):
                response = self.client.get(
                    listing, {"sort": sort, "overdue": "1", "communication": "never"}
                )
                rows = response.context["page_obj"]
                self.assertEqual(len(rows), 2)
                self.assertGreater(rows[0].rank_value, 0)
                self.assertContains(response, "Oldest")
            draft = self.client.get(self.url).context["draft"]
            self.assertIn("past its due date", draft)
            self.assertNotIn("₹", draft)

    def test_missing_phone_allows_preview_only(self):
        self.contact.delete()
        response = self.client.get(self.url)
        self.assertContains(response, "WhatsApp preview")
        self.assertContains(response, "Add a phone number")
        self.assertContains(response, "Due date:")
        self.assertNotContains(response, "Open WhatsApp")
        self.assertTrue(self.send("start", recipient="yes")["error"])

    def test_quick_followup_and_whatsapp_confirmation(self):
        self.send("grant", permission="yes")
        self.send("start", recipient="yes")
        pending = self.client.get(self.url)
        self.assertContains(pending, "Yes, sent")
        self.assertNotContains(pending, "Private note")
        self.assertNotContains(pending, "Choose date")
        self.assertTrue(self.send("resolve", outcome="sent")["saved"])
        for n in (1, 3, 7):
            context = self.send("schedule", days=str(n))
            self.assertEqual(
                context["task"].follow_up, timezone.localdate() + timedelta(days=n)
            )

    def test_messages(self):
        for purpose in ("review", "due", "status"):
            for language in ("ta", "en"):
                body = message(self.tenant, self.loan, purpose, language)
                self.assertNotRegex(body.lower(), r"interest|rate|வட்டி|விகித|%")
                self.assertNotIn(self.loan.display_reference, body)
                self.assertIn(self.tenant.name, body)
