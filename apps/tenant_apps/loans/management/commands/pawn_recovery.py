from apps.tenant_apps.loans.management.recovery import NativeRecoveryCommand
from apps.tenant_apps.loans.services import pawn_recovery


class Command(NativeRecoveryCommand):
    help = "Export a native ordinary Loans backup or preview/confirm an empty-destination offline recovery."
    recovery = pawn_recovery
