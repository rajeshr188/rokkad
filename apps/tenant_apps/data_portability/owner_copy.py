"""Current Cloud business package. Only signed snapshots, never arbitrary table input."""

import json
from pathlib import PurePosixPath
from tempfile import TemporaryFile
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from django.apps import apps
from django.core.files.base import ContentFile
from django.db import connection, models, transaction
from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company, Membership
from apps.orgs.services.business_presentation import restore_business_presentation
from apps.tenant_apps.loans import models as loans
from apps.tenant_apps.loans.services import pawn_recovery as inventory
from apps.tenant_apps.loans.services import servicing_bundle
from apps.tenant_apps.loans.services.event_recording import _fingerprint
from apps.tenant_apps.loans.services.native_archive import digest, json_bytes
from apps.tenant_apps.loans.services.opening_evidence import read_opening_evidence

from django.core.signing import BadSignature
from apps.tenant_apps.loans.services.verification_report import (
    bind_restored_count,
    check_restored_observations,
)

from .business_package import MAX_FILE, MAX_MEDIA
from .copy_file import MAX_COPY, CopyError, seal, unseal
from .models import BusinessPackageReceipt, SimpleBusinessWorkbookJob

PROFILE = "rokkad-business-package/6"
MAX_ROWS = 250000
MAX_ROW = 4 * 1024 * 1024
PARTY = "PartyCodeSequence Party PartyAddress PartyContactMethod PartyIdentifier PartyDocument PartyPhoto PartyRelationship PartyRoleType PartyRole PartyContactConsent"
IDENTITIES = "PartyIdentity SourceIdentity ChildIdentity ChildSourceIdentity"


def _tables():
    # Explicit inventory shared with Loans. No trigger bypass, DDL, database
    # credentials, access grants, message queues or arbitrary model discovery.
    tables = [
        apps.get_model(app, name)
        for app, names in (
            ("party", PARTY),
            ("rates", "RateSource Rate"),
            (
                "jewellery",
                "Document Stock StockChange TradeLine Position Tender Allocation Observation",
            ),
            ("data_portability", IDENTITIES),
        )
        for name in names.split()
    ]
    ordinary = list(inventory._models())
    for model in (
        loans.LoanLicense,
        loans.LoanLicenseRevision,
        loans.LoanSeries,
        loans.LegacyRepaymentTerms,
        loans.PawnStorageLocation,
    ):
        ordinary.remove(model)
        tables.append(model)
    ordinary.remove(loans.PawnCollateralCustodyEvent)
    return tables + ordinary + [loans.PawnCollateralCustodyEvent]


def _media(archive, file, index):
    if not file:
        return None
    path = PurePosixPath(file.name)
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in file.name
        or index >= min(MAX_MEDIA, 20000)
    ):
        raise CopyError("Check the business attachment paths and file count.")
    if file.instance._meta.app_label == "loans":
        prefix = f"workspace-{file.instance.workspace_id}"
        if not (
            prefix in path.parts
            or file.name.startswith(f"legacy_import/{file.instance.workspace_id}/")
            or (
                isinstance(file.instance, loans.PawnCollateralPhoto)
                and file.name.startswith("loans/collateral/")
            )
        ):
            raise CopyError("A private attachment has an unexpected workspace path.")
    elif file.instance._meta.app_label == "party":
        allowed = (
            "party_profile_photos/",
            f"legacy_import/{file.instance.workspace_id}/",
        )
        if file.instance._meta.model_name == "partydocument":
            allowed = (
                f"party_documents/{file.instance.party_id}/",
                f"legacy_import/{file.instance.workspace_id}/",
            )
        if not file.name.startswith(allowed):
            raise CopyError("Check the original customer attachment path.")
    elif not file.name.startswith("company_logos/"):
        raise CopyError("Check the original logo path.")
    if file.size > MAX_FILE:
        raise CopyError("An attachment exceeds the supported 32 MB.")
    with file.open("rb") as stream:
        data = stream.read(MAX_FILE + 1)
    if not data or len(data) > MAX_FILE:
        raise CopyError("An attachment is empty or exceeds 32 MB.")
    if file.instance._meta.app_label == "loans":
        inventory._file_evidence(file.instance, file.field, data)
    member = f"media/{index}{path.suffix}"
    archive.writestr(member, data, compress_type=0)
    return dict(member=member, sha256=digest(data), filename=path.name)


def _reviewed_registers(workspace):
    return list(
        AuditLog.objects.filter(
            company=workspace,
            action="SETTINGS_UPDATE",
            success=True,
            data__entity="chronological_ticket_register",
            data__reviewed_retained_numbers__isnull=False,
        )
        .order_by("pk")
        .values_list("data", flat=True)
    )


def _write(archive, workspace):
    for model in apps.get_app_config("loans").get_models():
        if (
            model.__name__.startswith("Khata")
            and model.objects.filter(workspace=workspace).exists()
        ):
            raise CopyError(
                "This workspace has records outside the pawn business copy. Nothing was omitted."
            )
    counts = {}
    index = 0
    total = 0
    logo = _media(archive, workspace.logo, index)
    index += bool(logo)
    manifest = dict(
        profile=PROFILE,
        workspace=workspace.pk,
        owner=workspace.owner_id,
        created=timezone.now().isoformat(),
        counts=counts,
        registers=_reviewed_registers(workspace),
        presentation=dict(
            source_name=workspace.name,
            theme=workspace.theme,
            loan_workflow=workspace.loan_workflow,
            logo=logo,
        ),
    )
    for model in _tables():
        name = model.__name__
        fields = [
            f for f in model._meta.concrete_fields if isinstance(f, models.FileField)
        ]
        count = 0
        # A single stream per table keeps the ZIP directory small.
        with TemporaryFile() as rows:
            stored_fields = [f for f in model._meta.concrete_fields if not f.generated]
            for obj in (
                model._base_manager.filter(workspace_id=workspace.pk)
                .order_by("pk")
                .iterator(chunk_size=128)
            ):
                row = inventory._row(obj, stored_fields)
                for field in fields:
                    if row[field.attname]:
                        row[field.attname] = _media(
                            archive, getattr(obj, field.name), index
                        )
                        index += 1
                line = json_bytes(row) + b"\n"
                count += 1
                total += 1
                if (
                    total > MAX_ROWS
                    or len(line) > MAX_ROW
                    or (model is loans.PawnLoan and count > 50000)
                    or rows.tell() + archive.fp.tell() + len(line) > MAX_COPY - 65536
                ):
                    raise CopyError(
                        "Business copy exceeds the supported size. No partial copy was made."
                    )
                rows.write(line)
            if count:
                counts[name] = count
                rows.seek(0)
                with archive.open(name + ".jsonl", "w") as output:
                    while block := rows.read(262144):
                        output.write(block)
    counts["files"] = index
    archive.writestr("manifest.json", json_bytes(manifest))
    return counts


def _fresh(workspace, actor):
    workspace = Company.all_objects.select_for_update().get(pk=workspace.pk)
    if (
        workspace.owner_id != actor.pk
        or workspace.logo
        or Membership.objects.filter(company=workspace).exclude(user=actor).exists()
    ):
        raise CopyError(
            "Use an empty workspace with only its owner and no existing logo."
        )
    for app in (
        "party",
        "loans",
        "rates",
        "notify_v2",
        "data_portability",
        "jewellery",
    ):
        for model in apps.get_app_config(app).get_models():
            if (
                model is not SimpleBusinessWorkbookJob
                and model._base_manager.filter(workspace_id=workspace.pk).exists()
            ):
                raise CopyError(
                    "Restore needs an empty workspace. Existing records or setup cannot be overwritten."
                )
    return workspace


def _source_rows(archive, name, count):
    if count:
        with archive.open(name + ".jsonl") as rows:
            for _ in range(count):
                yield json.loads(rows.readline(MAX_ROW + 1))
            if rows.read(1):
                raise CopyError("The copy has extra records.")


def _earlier_schedules(archive, counts):
    """Join the two original v6 streams by source identity, never by name."""
    headers = {}
    for row in _source_rows(archive, "LoanProduct", counts["LoanProduct"]):
        if (
            set(row)
            != {
                "id",
                "workspace_id",
                "code",
                "name",
                "is_active",
                "created_at",
                "updated_at",
                "created_by_id",
                "updated_by_id",
            }
            or row["id"] in headers
        ):
            raise CopyError("The earlier repayment schedule identity is ambiguous.")
        headers[row["id"]] = row
    used = set()
    for row in _source_rows(
        archive, "LoanProductVersion", counts["LoanProductVersion"]
    ):
        header = headers.get(row.pop("product_id"))
        if not header or header["workspace_id"] != row["workspace_id"]:
            raise CopyError("The earlier schedule does not match this workspace.")
        used.add(header["id"])
        yield dict(
            row,
            code=header["code"],
            name=header["name"],
            is_active=header["is_active"],
            source_catalogue_id=header["id"],
            source_created_at=header["created_at"],
            source_updated_at=header["updated_at"],
            source_created_by_id=header["created_by_id"],
            source_updated_by_id=header["updated_by_id"],
        )
    if used != headers.keys():
        raise CopyError("A repayment schedule has no supporting version.")


def _rows(archive, model, counts):
    name = model.__name__
    earlier = "LoanProductVersion" in counts
    if earlier and model is loans.LegacyRepaymentTerms:
        yield from _earlier_schedules(archive, counts)
        return
    terms = {}
    if earlier and model is loans.PawnLoan:
        for version in _earlier_schedules(archive, counts):
            terms[version["id"]] = {
                "operational_grace_days": int(version["operational_grace_days"]),
                **{
                    key: version[key]
                    for key in (
                        "repayment_structure",
                        "amortisation_method",
                        "payment_frequency",
                        "extra_payment_rule",
                        "calculation_contract_version",
                    )
                },
            }
    # Earlier signed v6 files predate packet counts. Preserve the
    # original article evidence and leave its packet status unknown.
    additions = {
        "PawnCollateralItem": {"packet_number": "1"},
        "PawnPhysicalVerificationSession": {
            "scope_license_id": None,
            "scope_series_id": None,
        },
        "PawnPhysicalVerificationExpectation": {
            "packet_number": None,
            "paid_held": None,
        },
        "PawnPhysicalVerificationObservation": {"sealed_packet": None},
    }.get(name)
    for row in _source_rows(archive, name, counts.get(name, 0)):
        if model is loans.PawnLoan and "agreed_repayment_terms" not in row:
            source = row["product_version_id"]
            if source is not None and source not in terms:
                raise CopyError("The original repayment schedule is missing.")
            row["agreed_repayment_terms"] = terms.get(source)
        if name == "PawnPhysicalVerificationSession":
            row.setdefault("counter_membership_ids", "[]")
            row.setdefault("count_policy", {})
            row.setdefault("count_events", [])
            row.setdefault("signed_report", "")
        if additions and additions.keys().isdisjoint(row):
            row.update(additions)
        yield row


def _allocate(archive, tables, counts):
    # Allocate only new local keys. Forward and circular links are checked by
    # PostgreSQL before commit. No setval, identity override or source PK reuse.
    ids = {}
    with connection.cursor() as cursor:
        for model in tables:
            mapping = ids[model.__name__] = {}
            count = counts.get(model.__name__, 0)
            if count:
                cursor.execute(
                    "SELECT nextval(pg_get_serial_sequence(%s,%s)) FROM generate_series(1,%s)",
                    [model._meta.db_table, model._meta.pk.column, count],
                )
                for row, key in zip(
                    _rows(archive, model, counts), cursor.fetchall(), strict=True
                ):
                    mapping[int(row["id"])] = key[0]
                if len(mapping) != count:
                    raise CopyError("Duplicate record identity.")
    return ids


def _remap(obj, ids, public, balances, external, event_keys):
    if isinstance(
        obj,
        (
            loans.PawnLoanEvent,
            loans.LoanChangeLog,
            loans.HistoricalLoanImport,
            loans.PawnLoanDisbursalSnapshot,
            loans.PawnLoanApprovalSnapshot,
            loans.PawnLoanRelease,
            loans.PawnLoanRenewal,
        ),
    ):
        loan = obj.source_loan if isinstance(obj, loans.PawnLoanRenewal) else obj.loan
        scope = dict(
            external,
            series_id=loan.series_id,
            license_id=loan.license_id,
            license_revision_id=loan.license_revision_id,
            licence_revision_id=loan.license_revision_id,
            product_version_id=loan.product_version_id,
        )
        for field in (
            "metadata",
            "payload",
            "references",
            "valuation_snapshot",
            "evidence",
        ):
            if not hasattr(obj, field):
                continue
            value = getattr(obj, field)
            if not isinstance(value, dict):
                continue
            setattr(
                obj,
                field,
                servicing_bundle._adapt(
                    value, refs=ids, external=scope, numbers={}, event_keys=event_keys
                ),
            )

    if isinstance(obj, loans.PawnLoanCurrentBalance):
        old = obj.source_fingerprint
        if obj.interest_position:
            obj.interest_position["items"] = {
                str(ids["PawnCollateralItem"][int(pk)]): value
                for pk, value in obj.interest_position["items"].items()
            }
            obj.source_fingerprint = obj.accepted_fingerprint(obj.loan.state)
        balances[obj.loan_id] = (old, obj.source_fingerprint)
    elif isinstance(obj, loans.PawnLoanPayment) and obj.principal_allocation:
        allocation = obj.principal_allocation
        allocation["items"] = {
            str(ids["PawnCollateralItem"][int(pk)]): value
            for pk, value in allocation["items"].items()
        }
        old, new = balances[obj.loan_id]
        if allocation["after"] == old:
            allocation["after"] = new
    elif isinstance(obj, loans.LoanChangeLog):
        data = obj.metadata or {}
        for key, table in (
            ("payment_id", "PawnLoanPayment"),
            ("balance_id", "PawnLoanCurrentBalance"),
        ):
            if data.get(key):
                data[key] = ids[table][int(data[key])]
        if obj.event_kind == "PACKET_GROUPED":
            for change in data["packets"]:
                change[0] = public[change[0]]
        if data.get("collateral_id") in public:
            data["collateral_id"] = public[data["collateral_id"]]
        if "original_appraisals" in data:
            data["original_appraisals"] = {
                str(ids["PawnCollateralItem"][int(pk)]): amount
                for pk, amount in data["original_appraisals"].items()
            }
        for key in ("interest_position_before", "interest_position_after"):
            if data.get(key):
                data[key]["items"] = {
                    str(ids["PawnCollateralItem"][int(pk)]): value
                    for pk, value in data[key]["items"].items()
                }
    elif isinstance(obj, loans.HistoricalLoanImport):
        for field, table in (
            ("items", "PawnCollateralItem"),
            ("events", "PawnLoanEvent"),
        ):
            if field in obj.references and isinstance(obj.references[field], dict):
                obj.references[field] = {
                    key: ids[table][value]
                    for key, value in obj.references[field].items()
                }
    elif isinstance(obj, loans.PawnLoanRelease):
        snapshot = obj.valuation_snapshot or {}
        if snapshot.get("payment_id"):
            snapshot["payment_id"] = ids["PawnLoanPayment"][snapshot["payment_id"]]
    elif isinstance(obj, loans.LoanDocumentIssue):
        if obj.source_snapshot:
            obj.source_snapshot["workspace_id"] = obj.workspace_id
        previous = obj.source_id
        obj.source_id = str(ids[obj.source_type][int(previous)])
        prefix = f"current-state-ticket:{previous}"
        if obj.source_fingerprint == prefix or obj.source_fingerprint.startswith(
            prefix + ":"
        ):
            suffix = obj.source_fingerprint[len(prefix) :]
            if suffix:
                log = ids["LoanChangeLog"][int(suffix.removeprefix(":correction:"))]
                suffix = f":correction:{log}"
            obj.source_fingerprint = f"current-state-ticket:{obj.source_id}" + suffix
            if obj.source_snapshot:
                obj.source_snapshot["document_fingerprint"] = obj.source_fingerprint
    elif isinstance(obj, loans.AuctioneerHandover):
        obj.loan_ids = [ids["PawnLoan"][pk] for pk in obj.loan_ids]
    elif isinstance(obj, loans.FundingPledgeItem):
        obj.source_pawn_loan_id = ids["PawnLoan"][obj.source_pawn_loan_id]
    elif isinstance(obj, loans.PawnLoanEvent):
        if obj.event_kind == "OPENING_CORRECTION":
            correction = obj.payload["agreement_correction"]
            prior = loans.PawnLoanEvent.objects.get(
                workspace_id=obj.workspace_id,
                loan_id=obj.loan_id,
                pk=correction["source_event_id"],
            )
            correction["before_sha256"] = servicing_bundle.digest(
                prior.payload["opening"]
            )
        obj.payload_fingerprint = _fingerprint(obj.payload)
        key = f"loans:{obj.loan_id}:{obj.event_kind}:{obj.payload_fingerprint}"
        event_keys[obj.idempotency_key] = key
        obj.idempotency_key = key


def _save_file(file, entry, archive, saved):
    data = archive.read(entry["member"])
    if digest(data) != entry["sha256"]:
        raise CopyError("An attachment failed verification.")
    filename = entry["filename"]
    if isinstance(file.instance, loans.HistoricalLoanAttachment):
        filename = f"loans/portable/workspace-{file.instance.workspace_id}/attachments/{uuid4().hex}/{filename}"
    file.save(filename, ContentFile(data), save=False)
    saved.append((file.storage, file.name))
    with file.open("rb") as stream:
        if digest(stream.read(MAX_FILE + 1)) != entry["sha256"]:
            raise CopyError("A restored attachment failed readback.")


def _insert(archive, manifest, workspace, ids, saved):
    external = dict(
        workspace_id=workspace.pk,
        source_workspace_id=manifest["workspace"],
        party_refs={str(pk): value for pk, value in ids["Party"].items()},
    )
    event_keys = {}
    snapshots = {}
    completed = {}
    public = {}
    balances = {}
    # Replay the real chain through the ordinary movement guards. A dated
    # restatement records evidence only and does not move the item again.
    initial = {}
    final = {}
    locations = {}
    for move in _rows(archive, loans.PawnCollateralStorageMovement, manifest["counts"]):
        start = move["from_location_id"]
        locations.setdefault(
            ids["PawnCollateralItem"][int(move["collateral_item_id"])],
            ids["PawnStorageLocation"][int(start)] if start else None,
        )
    for event in _rows(archive, loans.PawnCollateralCustodyEvent, manifest["counts"]):
        if not event["restatement_of_id"]:
            initial.setdefault(
                ids["PawnCollateralItem"][int(event["collateral_item_id"])],
                event["from_state"],
            )
    for model in _tables():
        if model is loans.PawnPhysicalVerificationResolution:
            for pk, (by, at) in completed.items():
                loans.PawnPhysicalVerificationSession.objects.filter(
                    workspace=workspace, pk=pk
                ).update(status="COMPLETED", completed_by_id=by, completed_at=at)
        fields = [f for f in model._meta.concrete_fields if not f.generated]
        quote = connection.ops.quote_name
        columns = ", ".join(quote(f.column) for f in fields)
        sql = f"INSERT INTO {quote(model._meta.db_table)} ({columns}) VALUES ({', '.join(['%s'] * len(fields))})"
        with connection.cursor() as cursor:
            for row in _rows(archive, model, manifest["counts"]):
                if (
                    set(row) != {f.attname for f in fields}
                    or int(row["workspace_id"]) != manifest["workspace"]
                ):
                    raise CopyError(
                        "The schema or workspace identity does not match this copy."
                    )
                values = {}
                files = []
                for field in fields:
                    raw = row[field.attname]
                    if field.primary_key:
                        value = ids[model.__name__][int(raw)]
                    elif field.name == "workspace":
                        value = workspace.pk
                    elif raw is None:
                        value = None
                    elif field.is_relation:
                        if field.related_model._meta.app_label == "accounts":
                            # Retain attribution within the same Cloud installation,
                            # without creating any account, grant or membership.
                            value = field.target_field.to_python(raw)
                        else:
                            value = ids[field.related_model.__name__][int(raw)]
                    elif field.name == "public_id" and field.unique:
                        value = uuid4()
                        public[raw] = str(value)
                    elif isinstance(field, models.FileField) and raw:
                        files.append((field.name, raw))
                        value = ""
                    else:
                        value = field.to_python(raw)
                    values[field.attname] = value
                obj = model(**values)
                if model is loans.PawnPhysicalVerificationSession:
                    if obj.status == "COMPLETED":
                        if not obj.signed_report:
                            raise CopyError(
                                "Historical unsigned vault count. Keep the original workspace. "
                                "This version cannot restore unsigned completions."
                            )
                        source = model(
                            **{
                                **values,
                                "workspace_id": manifest["workspace"],
                                "public_id": row["public_id"],
                            }
                        )
                        try:
                            bind_restored_count(source, obj, ids)
                        except (BadSignature, KeyError, TypeError, ValueError) as exc:
                            raise CopyError(
                                "The original vault report could not be verified."
                            ) from exc
                    elif (
                        obj.counter_membership_ids
                        or obj.count_events
                        or obj.signed_report
                        or obj.count_policy.get("blind")
                        or obj.count_policy.get("restore")
                    ):
                        raise CopyError(
                            "Complete the shared vault count before making a recovery copy."
                        )
                if model is loans.PawnLoan and (
                    obj.policy_snapshot_id or obj.disbursal_snapshot_id
                ):
                    snapshots[obj.pk] = (
                        obj.policy_snapshot_id,
                        obj.disbursal_snapshot_id,
                    )
                    obj.policy_snapshot_id = obj.disbursal_snapshot_id = None
                if (
                    model is loans.PawnPhysicalVerificationSession
                    and obj.status == "COMPLETED"
                ):
                    completed[obj.pk] = (obj.completed_by_id, obj.completed_at)
                    obj.status = "OPEN"
                    obj.completed_by_id = obj.completed_at = None
                if model is loans.PawnCollateralItem:
                    final[obj.pk] = (obj.custody_state, obj.current_storage_location_id)
                    obj.custody_state = initial.get(obj.pk, obj.custody_state)
                    obj.current_storage_location_id = locations.get(
                        obj.pk, obj.current_storage_location_id
                    )
                if (
                    model is loans.PawnCollateralStorageMovement
                    and obj.workflow_source == "RENEWAL"
                ):
                    obj.source_reference = str(
                        ids["PawnLoanRenewal"][int(obj.source_reference)]
                    )
                _remap(obj, ids, public, balances, external, event_keys)
                for name, entry in files:
                    _save_file(getattr(obj, name), entry, archive, saved)
                # Preserve actual event times, including auto_now_add fields.
                cursor.execute(
                    sql,
                    [
                        field.get_db_prep_save(
                            getattr(obj, field.attname), connection=connection
                        )
                        for field in fields
                    ],
                )
                if (
                    model is loans.PawnCollateralCustodyEvent
                    and not obj.restatement_of_id
                ):
                    if (
                        loans.PawnCollateralItem.objects.filter(
                            pk=obj.collateral_item_id,
                            workspace=workspace,
                            custody_state=obj.from_state,
                        ).update(custody_state=obj.to_state)
                        != 1
                    ):
                        raise CopyError("Custody movement does not match its item.")
                if model is loans.PawnCollateralStorageMovement:
                    loans.PawnCollateralItem.objects.filter(
                        workspace=workspace, pk=obj.collateral_item_id
                    ).update(current_storage_location_id=obj.to_location_id)
    for pk, (policy, disbursal) in snapshots.items():
        loans.PawnLoan.objects.filter(workspace=workspace, pk=pk).update(
            policy_snapshot_id=policy, disbursal_snapshot_id=disbursal
        )
    if (
        any(
            final.pop(pk) != (state, location)
            for pk, state, location in loans.PawnCollateralItem.objects.filter(
                workspace=workspace
            )
            .values_list("pk", "custody_state", "current_storage_location_id")
            .iterator()
        )
        or final
    ):
        raise CopyError("The final physical custody differs from the copy.")
    for event in (
        loans.PawnLoanEvent.objects.filter(
            workspace=workspace, event_kind="MIGRATION_OPENING"
        )
        .select_related("loan")
        .iterator(chunk_size=128)
    ):
        read_opening_evidence(event.loan, event)
    return public


def _reconcile(archive, workspace, counts, ids):
    """Read back the durable facts independently of the insert path."""
    for table in _tables():
        records = table._base_manager.filter(workspace_id=workspace.pk)
        if records.count() != counts.get(table.__name__, 0):
            raise CopyError("Destination counts did not reconcile.")
        if table._meta.app_label != "jewellery" and table not in (
            loans.LegacyRepaymentTerms,
            loans.PawnLoan,
            loans.PawnLoanCurrentBalance,
            loans.PawnLoanPayment,
            loans.PawnCollateralItem,
            loans.PawnLoanRelease,
            loans.PawnLoanRenewal,
            loans.LoanNumberSequence,
            loans.LoanDocumentIssue,
            loans.PawnLoanEvent,
            loans.LoanChangeLog,
            loans.PawnPhysicalVerificationSession,
            loans.PawnPhysicalVerificationExpectation,
            loans.PawnPhysicalVerificationResolution,
            loans.PawnPhysicalVerificationObservation,
            loans.PawnStorageLocation,
            loans.PawnCollateralStorageMovement,
        ):
            continue
        # Generated local keys and embedded mappings change. Compare actual
        # scalar values and all local FKs, including custody and renewal links.
        fields = [
            f
            for f in table._meta.concrete_fields
            if not f.generated
            and not isinstance(f, models.FileField)
            and (
                table._meta.app_label == "jewellery"
                or not isinstance(f, models.JSONField)
                or f.name
                in (
                    "agreed_interest_terms",
                    "agreed_repayment_terms",
                    "skipped_earlier_numbers",
                )
            )
            and f.name
            not in (
                "public_id",
                "idempotency_key",
                "payload_fingerprint",
                "source_fingerprint",
                "source_id",
            )
        ]
        for original, restored in zip(
            _rows(archive, table, counts),
            records.order_by("pk").iterator(chunk_size=128),
            strict=True,
        ):
            actual = inventory._row(restored, fields)
            for field in fields:
                key = field.attname
                expected = original[key]
                if field.primary_key:
                    expected = str(ids[table.__name__][int(expected)])
                elif field.name == "workspace":
                    expected = str(workspace.pk)
                elif (
                    field.is_relation
                    and expected is not None
                    and field.related_model._meta.app_label != "accounts"
                ):
                    expected = str(ids[field.related_model.__name__][int(expected)])
                if (
                    table is loans.PawnCollateralStorageMovement
                    and key == "source_reference"
                    and original["workflow_source"] == "RENEWAL"
                ):
                    expected = str(ids["PawnLoanRenewal"][int(expected)])
                if (
                    table is loans.PawnPhysicalVerificationSession
                    and key == "counter_membership_ids"
                ):
                    # Historical names are signed. Destination membership grants must be empty.
                    expected = "[]"
                if actual[key] != expected:
                    raise CopyError(
                        f"Check {table.__name__} {field.name}. The restored value differs from the copy."
                    )


def _restore(archive, workspace, actor, checksum, saved):
    manifest = json.loads(archive.read("manifest.json"))
    if manifest["profile"] != PROFILE or manifest["owner"] != actor.pk:
        raise CopyError("Use a Cloud copy created by your owner account.")
    workspace = _fresh(workspace, actor)
    counts = manifest["counts"]
    tables = _tables()
    historical = {"LoanProduct", "LoanProductVersion"}
    if historical.intersection(counts):
        if not historical.issubset(counts) or "LegacyRepaymentTerms" in counts:
            raise CopyError("The copy mixes or omits repayment schedule records.")
        counts = dict(counts, LegacyRepaymentTerms=counts["LoanProductVersion"])
    if set(counts) - ({"files"} | historical | {table.__name__ for table in tables}):
        raise CopyError("This copy requires a different Cloud version.")
    from apps.tenant_apps.loans.current_state_rollout import (
        workspace_uses_current_lending,
    )

    if not workspace_uses_current_lending(workspace) and any(
        counts.get(t.__name__) for t in tables if t._meta.app_label == "loans"
    ):
        raise CopyError(
            "Choose a lending-enabled destination for a copy containing pawn records."
        )
    ids = _allocate(archive, tables, counts)
    public = _insert(archive, dict(manifest, counts=counts), workspace, ids, saved)
    for session in loans.PawnPhysicalVerificationSession.objects.filter(
        workspace=workspace, status="COMPLETED"
    ).iterator(chunk_size=10):
        try:
            check_restored_observations(session)
        except (BadSignature, KeyError, TypeError, ValueError) as exc:
            raise CopyError(
                "The restored vault observations do not match the signed report."
            ) from exc
    for register in manifest["registers"]:
        register["series_id"] = ids["LoanSeries"][register["series_id"]]
        AuditLog.log(
            "SETTINGS_UPDATE",
            company=workspace,
            user=actor,
            success=True,
            description="Restored reviewed register reservations.",
            data=register,
        )
    restore_business_presentation(
        workspace=workspace,
        actor=actor,
        values=manifest["presentation"],
        load_file=lambda entry: entry,
        save_file=lambda file, entry: _save_file(file, entry, archive, saved),
    )
    connection.check_constraints()
    _reconcile(archive, workspace, counts, ids)
    if len(saved) != counts["files"]:
        raise CopyError("The number of restored files differs from the copy.")
    results = list(ids["PawnLoan"].values())
    source = json_bytes(dict(manifest=manifest, public_ids=public))
    receipt = BusinessPackageReceipt(
        workspace=workspace,
        created_by=actor,
        source_sha256=checksum,
        source_file_sha256=digest(source),
        summary=dict(profile=PROFILE, counts=dict(loans=len(results))),
        results=results,
    )
    receipt.source.save("source.json", ContentFile(source), save=False)
    saved.append((receipt.source.storage, receipt.source.name))
    receipt.save()
    AuditLog.log(
        "DATA_IMPORT",
        company=workspace,
        user=actor,
        success=True,
        description="Restored owner business copy.",
        data={"copy": str(receipt.public_id)},
    )
    return manifest["counts"]


def run_copy(job, workspace, saved):
    if job.operation == job.Operation.COPY:
        with TemporaryFile() as plain:
            with ZipFile(
                plain, "w", compression=ZIP_DEFLATED, compresslevel=1
            ) as archive:
                counts = _write(archive, workspace)
            seal(job, plain)
            return counts
    with unseal(job) as (plain, checksum), ZipFile(plain) as archive:
        preview = job.operation == job.Operation.CHECK
        if not preview and checksum != job.parameters["checksum"]:
            raise CopyError("The copy changed after preview.")
        with transaction.atomic():
            # The destination is empty in planner statistics throughout restore.
            # Avoid a workspace scan for each ID in deferred guards and receipts.
            with connection.cursor() as cursor:
                cursor.execute("SHOW plan_cache_mode")
                previous_mode = cursor.fetchone()[0]
                cursor.execute("SET LOCAL plan_cache_mode = force_generic_plan")
            counts = _restore(archive, workspace, job.requested_by, checksum, saved)
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('plan_cache_mode', %s, true)", [previous_mode]
                )
            if preview:
                job.parameters = {"checksum": checksum}
                transaction.set_rollback(True)
            elif job.counts != counts:
                raise CopyError("Restored totals differ from preview.")
        return counts
