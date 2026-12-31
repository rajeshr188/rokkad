from apps.tenant_apps.loans.management.recovery import NativeRecoveryCommand
from apps.tenant_apps.loans.services import khata_recovery


class Command(NativeRecoveryCommand):
    help = "Export a native khata backup or preview/confirm an empty-destination offline recovery."
    recovery = khata_recovery
