"""Linux sender wrapper. Requires a separately reviewed private release binding."""

import os

if __package__:
    from . import whatsapp_sender as sender
else:  # systemd executes this file directly.
    import whatsapp_sender as sender


CHILD = (
    r"""
import json, os, sys
from datetime import datetime
packet = json.load(sys.stdin)
binding, check = packet['binding'], packet['check']
"""
    + sender.CHILD_READINESS
    + r"""if not check:
    for pair in policy['cohort']:
        call_command('process_subscription_whatsapp', workspace_id=pair['workspace_id'], limit=10)
print(json.dumps({'readiness_passed': True, 'check_only': check}))
"""
)


def read_binding(path):
    return sender.read_binding(
        path, template_purposes={"trial", "paid", "ending"}, scope="subscription"
    )


def main():
    parser = sender.argument_parser(__doc__)
    args = parser.parse_args()
    os.umask(0o077)
    binding = read_binding(args.binding)
    sender.run_sender(
        binding,
        name="subscription",
        check=args.check,
        child=CHILD,
        report_keys={"window_open", "reminder_delivery_id", "results"},
    )


if __name__ == "__main__":
    sender.run_cli(main)
