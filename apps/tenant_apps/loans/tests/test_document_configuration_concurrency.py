"""Real connections racing draft cleanup, activation and reusable workflow copies."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.db import connection, connections
from django.test import TransactionTestCase

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.documents.ticket_setup import (
    setup_ticket_layout,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutAssignment,
    LoanDocumentPrintProfileAssignment,
)
from apps.tenant_apps.loans.services import (
    LoanDocumentLayoutService,
    LoanDocumentPrintProfileService,
)
from apps.tenant_apps.loans.services.document_revision_management import (
    apply_revision_action,
    revision_action_review,
)
from apps.tenant_apps.loans.services.ticket_starters import create_ticket_from_starter
from apps.tenant_apps.loans.services.ticket_template_activation import (
    use_ticket_template,
    use_ticket_template_preset,
)


class DocumentConfigurationConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create_user(username=uuid4().hex)
        self.workspace = Company.objects.create(
            name="Fictional concurrent printing",
            schema_name=uuid4().hex,
            owner=self.actor,
            creator=self.actor,
        )
        role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.create(company=self.workspace, user=self.actor, role=role)

    def _assert_delete_activation_race(self, *, preset):
        with workspace_context(self.workspace.pk):
            revision = LoanDocumentLayoutService.create_layout(
                workspace=self.workspace,
                document_type="loan_ticket",
                name="Race draft",
                definition=setup_ticket_layout().canonical_dict(),
                actor=self.actor,
            )
            definition = ticket_paper_preset("A4_SIDE_BY_SIDE")
            paper = LoanDocumentPrintProfileService.create_profile(
                workspace=self.workspace,
                document_type="loan_ticket",
                name=definition.name,
                definition=definition.canonical_dict(),
                actor=self.actor,
            )
            token = revision_action_review(
                revision=revision, action="delete", actor=self.actor
            )["review_token"]
        revision_held, company_held = Event(), Event()
        original_audit = LoanDocumentLayoutService._audit

        def audit(owner, actor, request, action, facts):
            if action == "draft_deleted":
                revision_held.set()
                self.assertTrue(
                    company_held.wait(10),
                    "Activation did not acquire its Workspace lock.",
                )
            return original_audit(owner, actor, request, action, facts)

        def delete():
            try:
                with workspace_context(self.workspace.pk):
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout='5s'")
                    apply_revision_action(
                        revision=revision,
                        action="delete",
                        review_token=token,
                        actor=self.actor,
                    )
                return "deleted"
            finally:
                connections.close_all()

        def observe_company(execute, sql, params, many, context):
            result = execute(sql, params, many, context)
            if '"orgs_company"' in sql and "FOR " in sql and "UPDATE" in sql:
                company_held.set()
            return result

        def activate():
            try:
                self.assertTrue(revision_held.wait(10))
                with (
                    workspace_context(self.workspace.pk),
                    connection.execute_wrapper(observe_company),
                ):
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout='5s'")
                    arguments = {
                        "workspace": self.workspace,
                        "revision": revision,
                        "actor": self.actor,
                        "layout_hash": revision.content_hash,
                        "profile_hash": paper.content_hash,
                    }
                    if preset:
                        use_ticket_template_preset(
                            **arguments, preset="A4_SIDE_BY_SIDE"
                        )
                    else:
                        use_ticket_template(**arguments, profile_revision=paper)
                return "activated"
            except ObjectDoesNotExist:
                return "unavailable"
            finally:
                connections.close_all()

        with patch.object(LoanDocumentLayoutService, "_audit", side_effect=audit):
            with ThreadPoolExecutor(max_workers=2) as executor:
                first, second = executor.submit(delete), executor.submit(activate)
                self.assertEqual(
                    [first.result(timeout=20), second.result(timeout=20)],
                    ["deleted", "unavailable"],
                )
        with workspace_context(self.workspace.pk):
            self.assertFalse(LoanDocumentLayoutAssignment.objects.exists())
            self.assertFalse(LoanDocumentPrintProfileAssignment.objects.exists())
            paper.refresh_from_db()
            self.assertEqual(paper.state, "DRAFT")

    def test_deletion_racing_saved_pair_activation_does_not_deadlock(self):
        self._assert_delete_activation_race(preset=False)

    def test_deletion_racing_preset_activation_does_not_deadlock(self):
        self._assert_delete_activation_race(preset=True)

    def test_concurrent_example_copies_keep_name_allocation_serialized(self):
        ready = Barrier(2)

        def copy_example():
            try:
                with workspace_context(self.workspace.pk):
                    ready.wait(timeout=10)
                    revision, paper = create_ticket_from_starter(
                        workspace=self.workspace,
                        key="plain_form_v1",
                        actor=self.actor,
                    )
                    return (
                        revision.layout.name,
                        paper.profile.name,
                        revision.state,
                        paper.state,
                    )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            first, second = list(executor.map(lambda _: copy_example(), range(2)))
        self.assertNotEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])
        self.assertEqual(first[2:], ("DRAFT", "DRAFT"))
        self.assertEqual(second[2:], ("DRAFT", "DRAFT"))
        with workspace_context(self.workspace.pk):
            self.assertFalse(LoanDocumentLayoutAssignment.objects.exists())
            self.assertFalse(LoanDocumentPrintProfileAssignment.objects.exists())
