"""Reviewed cleanup of unused document drafts and retirement of published revisions."""

import hashlib
import json
import logging

from django.core import signing
from django.db import transaction
from django.utils.translation import gettext as _

from apps.tenant_apps.loans.models import (
    LoanDocumentAsset,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileRevision,
)
from .action_access import require_setup_administration
from .ticket_compatibility import lock_ticket_settings
from .document_layouts import LoanDocumentLayoutService, _require_workspace
from .print_profiles import LoanDocumentPrintProfileService

logger = logging.getLogger(__name__)
_SALT = "loans.document-revision-management.v1"


def _owner_and_service(revision):
    if isinstance(revision, LoanDocumentLayoutRevision):
        return revision.layout, LoanDocumentLayoutService
    if isinstance(revision, LoanDocumentPrintProfileRevision):
        return revision.profile, LoanDocumentPrintProfileService
    raise ValueError("Unsupported document revision.")


def assignment_scope(assignment):
    if assignment.series_id:
        return _("Series %(code)s · %(licence)s") % {
            "code": assignment.series.code,
            "licence": assignment.series.license.license_number,
        }
    if getattr(assignment, "license_id", None):
        return _("Licence %(number)s default") % {
            "number": assignment.license.license_number
        }
    return _("Workspace default")


def describe_revision_usage(revision):
    """Use prefetched assignments so list pages do not query per revision."""
    revision.usage_scopes = [
        assignment_scope(item) for item in revision.assignments.all() if item.is_active
    ]
    return revision


def _snapshot(revision, action, actor):
    if action not in {"delete", "retire"}:
        raise ValueError("Choose a supported revision action.")
    owner, _service = _owner_and_service(revision)
    assignments_query = revision.assignments.select_related("series__license").order_by(
        "pk"
    )
    if isinstance(revision, LoanDocumentLayoutRevision):
        assignments_query = assignments_query.select_related("license")
    assignments = list(assignments_query)
    active = [item for item in assignments if item.is_active]
    assets = (
        list(revision.assets.all().order_by("pk"))
        if isinstance(revision, LoanDocumentLayoutRevision)
        else []
    )
    has_issues = revision.issues.exists()
    blocker = ""
    if action == "delete":
        if revision.state != "DRAFT" or revision.published_at or revision.retired_at:
            blocker = _(
                "Only a never-published draft can be deleted. Retire published revisions instead."
            )
        elif assignments or has_issues:
            blocker = _(
                "This draft has assignment history or issued-document references and cannot be deleted."
            )
    elif revision.state != "PUBLISHED":
        blocker = _("Only published revisions can be retired.")
    facts = {
        "model": revision._meta.label_lower,
        "revision": revision.pk,
        "workspace": revision.workspace_id,
        "actor": actor.pk,
        "action": action,
        "name": owner.name,
        "version": revision.version,
        "state": revision.state,
        "hash": revision.content_hash,
        "published": str(revision.published_at),
        "retired": str(revision.retired_at),
        "assignments": [
            [item.pk, item.is_active, item.series_id, getattr(item, "license_id", None)]
            for item in assignments
        ],
        "assets": [[item.pk, item.file.name, item.sha256] for item in assets],
        "has_issues": has_issues,
    }
    fingerprint = hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()
    return {
        "fingerprint": fingerprint,
        "blocker": blocker,
        "assets": assets,
        "active": active,
    }


def revision_action_review(*, revision, action, actor):
    _require_workspace(revision.workspace_id)
    require_setup_administration(revision.workspace_id, actor)
    snapshot = _snapshot(revision, action, actor)
    return {
        "blocker": snapshot["blocker"],
        "asset_count": len(snapshot["assets"]),
        "scopes": [assignment_scope(item) for item in snapshot["active"][:100]],
        "scope_count": len(snapshot["active"]),
        "scopes_truncated": len(snapshot["active"]) > 100,
        "review_token": signing.dumps(snapshot["fingerprint"], salt=_SALT),
    }


def _remove_draft_file(storage, name):
    try:
        storage.delete(name)
    except Exception:
        # The committed database action must not become a failed HTTP response.
        logger.exception("Could not remove discarded document draft asset %s", name)


@transaction.atomic
def apply_revision_action(*, revision, action, review_token, actor, request=None):
    _require_workspace(revision.workspace_id)
    require_setup_administration(revision.workspace_id, actor)
    _owner_and_service(revision)
    if action == "retire":
        lock_ticket_settings(revision.workspace_id)
    owner_field = (
        "layout" if isinstance(revision, LoanDocumentLayoutRevision) else "profile"
    )
    # Match existing publication's joined revision/parent lock. The parent lock
    # also serializes cloning and removal of the final unused draft.
    revision = (
        type(revision)
        .objects.select_for_update()
        .select_related(owner_field)
        .get(pk=revision.pk, workspace_id=revision.workspace_id)
    )
    owner, service = _owner_and_service(revision)
    list(revision.assignments.select_for_update().order_by("pk"))
    snapshot = _snapshot(revision, action, actor)
    try:
        expected = signing.loads(review_token, salt=_SALT, max_age=900)
    except signing.BadSignature as exc:
        raise ValueError(
            _("The review expired or is invalid. Review this action again.")
        ) from exc
    if expected != snapshot["fingerprint"]:
        raise ValueError(
            _("This revision or its assignments changed. Review this action again.")
        )
    if snapshot["blocker"]:
        raise ValueError(snapshot["blocker"])
    if action == "retire":
        return service.retire(revision=revision, actor=actor, request=request)

    revision_id = revision.pk
    removable_files = []
    prefix = f"loans/documents/workspace-{revision.workspace_id}/layout-{owner.pk}/revision-{revision_id}/assets/"
    for asset in snapshot["assets"]:
        name = asset.file.name
        if (
            name.startswith(prefix)
            and not LoanDocumentAsset.objects.exclude(revision=revision)
            .filter(file=name)
            .exists()
        ):
            removable_files.append((asset.file.storage, name))
    service._audit(
        owner,
        actor,
        request,
        "draft_deleted",
        {
            "revision_id": revision_id,
            "version": revision.version,
            "hash": revision.content_hash,
            "asset_hashes": [asset.sha256 for asset in snapshot["assets"]],
        },
    )
    if snapshot["assets"]:
        # The exact unshared names above are the only files this action owns.
        # Clear references on the doomed draft rows before collecting deletions,
        # so django-cleanup cannot independently unlink shared/historical artwork.
        # A rollback restores these names along with the deleted rows.
        revision.assets.update(file="")
        revision.assets.all().delete()
    revision.delete()
    if not owner.revisions.exists():
        owner.delete()
    for storage, name in removable_files:
        transaction.on_commit(
            lambda storage=storage, name=name: _remove_draft_file(storage, name)
        )
