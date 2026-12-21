"""Offline Phase 1 projection of an unlocked Cloud ZIP or a completed legacy preview."""

import argparse
import json
import os
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile

PROFILE = "rokkad-pawn-facts/1"
KINDS = {
    "Party": "customer",
    "contact_customer": "customer",
    "LoanLicense": "licence",
    "girvi_license": "licence",
    "LoanSeries": "register",
    "girvi_series": "register",
    "PawnLoan": "loan",
    "girvi_loan": "loan",
    "PawnCollateralItem": "article",
    "girvi_loanitem": "article",
    "PawnLoanPayment": "payment",
    "girvi_loanpayment": "payment",
    "PawnLoanRelease": "release",
    "girvi_release": "release",
    "PawnLoanCurrentBalance": "balance",
    "PawnStorageLocation": "location",
    "LoanDocumentIssue": "issued_document",
}


def fact(table, row, *, namespace, legacy=False):
    """Keep source evidence beside the common fields. Never reconstruct absent facts."""
    kind = KINDS.get(table, "evidence")
    get = row.get
    facts = {}
    if kind == "customer":
        facts = dict(name=get("name" if legacy else "display_name"))
    elif kind == "licence":
        facts = dict(name=get("name"), number=get("license_number"))
    elif kind == "register":
        facts = dict(licence=get("license_id"), code=get("name" if legacy else "code"))
    elif kind == "loan":
        facts = dict(
            register=get("series_id"),
            customer=get("customer_id" if legacy else "borrower_id"),
            ticket=get("loan_id" if legacy else "loan_number"),
            issued=get("loan_date"),
            principal_inr=get("loan_amount" if legacy else "principal_amount"),
            monthly_percent=get("monthly_interest_rate"),
            tenure_months=get("tenure_months"),
            agreed_terms=get("agreed_interest_terms"),
            unknown_rules_on=get("unknown_rules_recorded_on"),
        )
    elif kind == "article":
        facts = dict(
            loan=get("loan_id"),
            description=get("itemdesc" if legacy else "description"),
            quantity=get("quantity"),
            net_g=get("net_weight"),
            gross_g=get("gross_weight"),
            purity_percent=get("purity" if legacy else "purity_percentage"),
            principal_inr=get("loanamount" if legacy else "allocated_principal"),
            monthly_percent=get("monthly_interest_rate"),
            custody=get("custody_state"),
            location=get("current_storage_location_id"),
            packet=get("packet_number"),
        )
    elif kind == "payment":
        facts = dict(
            loan=get("loan_id"),
            paid=get("payment_date"),
            principal_inr=get("principal_payment" if legacy else "principal_paid"),
            interest_inr=get("interest_payment" if legacy else "interest_paid"),
            fees_inr=get("fees_paid"),
            allocations=get("principal_allocation"),
            status=get("status"),
        )
    elif kind == "release":
        facts = dict(
            loan=get("loan_id"),
            date=get("release_date" if legacy else "effective_date"),
            reference=get("release_id" if legacy else "release_number"),
        )
    elif kind == "balance":
        facts = dict(
            loan=get("loan_id"),
            source=get("source"),
            as_of=get("position_date"),
            principal_inr=get("principal_outstanding"),
            interest_inr=get("interest_outstanding"),
            fees_inr=get("fees_outstanding"),
        )
    elif kind == "location":
        facts = dict(code=get("code"), name=get("name"), parent=get("parent_id"))
    elif kind == "issued_document":
        facts = dict(
            document_type=get("document_type"),
            source_type=get("source_type"),
            source=get("source_id"),
        )
    return dict(
        profile=PROFILE,
        namespace=namespace,
        table=table,
        key=str(row["id"]),
        kind=kind,
        facts=facts,
        evidence=row,
    )


def _lines(stream):
    while line := stream.readline(4 * 1024**2 + 1):
        if len(line) > 4 * 1024**2:
            raise ValueError("Oversized evidence row.")
        yield json.loads(line)


def exchange_rows(source, installation=None):
    if source.is_dir():
        if (source / "COMPLETE").read_text().strip() != "legacy-dump-preview/1":
            raise ValueError("Use a completed legacy preview.")
        summary = json.loads((source / "summary.json").read_bytes())
        namespace = summary["source_system"]
        counts = summary["counts"].copy()
        with (source / "records.jsonl").open("rb") as rows:
            for record in _lines(rows):
                identity = record["source"]
                table = identity["table"]
                if (
                    identity["source_system"] != namespace
                    or identity["id"] != record["facts"]["id"]
                ):
                    raise ValueError("Mixed legacy evidence.")
                counts[table] -= 1
                result = fact(table, record["facts"], namespace=namespace, legacy=True)
                result["review"] = {k: v for k, v in record.items() if k != "facts"}
                yield result
        if any(counts.values()):
            raise ValueError("Incomplete legacy preview.")
        return
    if not installation or not UUID(installation).int:
        raise ValueError("Supply a stable Cloud installation UUID.")
    with ZipFile(source) as archive:
        if archive.getinfo("manifest.json").file_size > 16 * 1024**2:
            raise ValueError("Manifest exceeds the exchange limit.")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest["profile"] != "rokkad-business-package/6":
            raise ValueError("Use a Cloud v6 owner ZIP.")
        namespace = f"cloud:{UUID(installation).hex}:{manifest['workspace']}"
        for table, count in manifest["counts"].items():
            if table == "files":
                continue
            with archive.open(table + ".jsonl") as rows:
                for row in _lines(rows):
                    if int(row["workspace_id"]) != manifest["workspace"]:
                        raise ValueError("Mixed workspace evidence.")
                    count -= 1
                    yield fact(table, row, namespace=namespace)
            if count:
                raise ValueError("Incomplete Cloud evidence.")


def write_facts(source, output, installation=None):
    # Never extract archive paths, follow links from records, or overwrite another copy.
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            for record in exchange_rows(source, installation):
                stream.write(
                    json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
                )
    except BaseException:
        output.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--installation")
    args = parser.parse_args()
    write_facts(args.source, args.output, args.installation)
