"""One exact reviewed service first attempt, with a separately bound Linux sender."""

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
binding, check, source = packet['binding'], packet['check'], packet['source']
"""
    + sender.CHILD_READINESS
    + r"""if not check:
    if source['workspace_id'] not in {pair['workspace_id'] for pair in policy['cohort']}:
        raise RuntimeError('source_outside_cohort')
    call_command('dispatch_reviewed_whatsapp_service', **source)
print(json.dumps({'readiness_passed': True, 'check_only': check}))
"""
)


def read_binding(path):
    return sender.read_binding(path, template_purposes={"service"}, scope="service")


def main():
    parser = sender.argument_parser(__doc__)
    for name in ("workspace", "announcement", "delivery"):
        parser.add_argument("--" + name + "-id", type=int)
    args = parser.parse_args()
    source = {
        name + "_id": getattr(args, name + "_id")
        for name in ("workspace", "announcement", "delivery")
    }
    if args.check:
        if any(value is not None for value in source.values()):
            parser.error("--check accepts no source IDs and cannot dispatch.")
    elif any(value is None or value <= 0 for value in source.values()):
        parser.error("Positive Workspace, announcement and delivery IDs are required.")
    os.umask(0o077)
    binding = read_binding(args.binding)
    if not args.check and source["workspace_id"] not in {
        pair["workspace_id"] for pair in binding["policy"]["cohort"]
    }:
        raise ValueError("source_outside_cohort")
    sender.run_sender(
        binding,
        name="service",
        check=args.check,
        child=CHILD,
        report_keys={"status", "first_attempt_only"},
        source=source,
    )


if __name__ == "__main__":
    sender.run_cli(main)
