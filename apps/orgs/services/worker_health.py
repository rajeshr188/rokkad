"""Best-effort report and export queue health receipts."""

import json
import logging
import os
from pathlib import Path
import tempfile
import time
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from apps.tenancy.context import workspace_context

logger = logging.getLogger(__name__)


def record_pass(name, **values):
    if os.environ.get("ROKKAD_HEALTH_RECEIPTS") != "1":
        return
    target = Path(f"/tmp/rokkad-{name}.json")
    try:
        if name == "reports":
            values = queue_counts(values["scopes"])
        with tempfile.NamedTemporaryFile(
            mode="w", dir=target.parent, delete=False
        ) as f:
            json.dump(dict(at=int(time.time()), **values), f)
        Path(f.name).replace(target)
    except Exception:
        logger.warning("Could not record %s worker health", name)


def queue_counts(scopes):
    from apps.tenant_apps.data_portability.models import SimpleBusinessWorkbookJob
    from apps.tenant_apps.loans.models import (
        LoanReportJob,
        PledgeBookReportJob,
    )

    now = timezone.now()
    counts = {k: dict(pending=0, late=0, failed=0) for k in ("reports", "exports")}
    pending = Q(status__in=["QUEUED", "RUNNING"])
    for pk in scopes:
        with workspace_context(pk):
            for model, key in (
                (LoanReportJob, "reports"),
                (PledgeBookReportJob, "reports"),
                (SimpleBusinessWorkbookJob, "exports"),
            ):
                jobs = model.objects.filter(workspace_id=pk)
                if key == "exports":
                    jobs = jobs.filter(operation="EXPORT")
                stats = jobs.filter(
                    status__in=["QUEUED", "RUNNING", "FAILED"]
                ).aggregate(
                    pending=Count("pk", filter=pending),
                    late=Count(
                        "pk",
                        filter=pending & Q(created_at__lt=now - timedelta(minutes=10)),
                    ),
                    failed=Count("pk", filter=Q(status="FAILED", expires_at__gt=now)),
                )
                for field, n in stats.items():
                    counts[key][field] += n
    return counts
