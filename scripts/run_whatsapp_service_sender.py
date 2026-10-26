"""One exact reviewed service first attempt, with a separately bound Linux sender."""

import argparse
from datetime import datetime, time
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from zoneinfo import ZoneInfo

CHILD = r"""
import json, os, sys
from datetime import datetime
packet = json.load(sys.stdin)
binding, check, source = packet['binding'], packet['check'], packet['source']
os.environ['PLATFORM_WHATSAPP_ACCESS_TOKEN'] = packet.pop('token')
os.environ['PLATFORM_WHATSAPP_DISPATCH_ENABLED'] = 'true'
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from apps.orgs.models import Company
from apps.platform_whatsapp.configuration import configuration_fingerprint, template_mapping, transport_blockers
from apps.platform_whatsapp.controls import pilot
from apps.platform_whatsapp.intents import TEMPLATE_REVISION
with connection.cursor() as cursor:
    cursor.execute('SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user')
    if cursor.fetchone() != (False, False):
        raise RuntimeError('restricted_runtime_required')
if configuration_fingerprint() != binding['sender_fingerprint']:
    raise RuntimeError('sender_binding_changed')
if not settings.PLATFORM_WHATSAPP_INTENTS_ENABLED:
    raise RuntimeError('source_intake_disabled')
policy = pilot(at=datetime.fromisoformat(binding['policy']['starts_at'])) if check else pilot()
if policy != binding['policy']:
    raise RuntimeError('pilot_binding_changed')
if set(transport_blockers()) - ({'dated_pilot_controls_required'} if check else set()):
    raise RuntimeError('transport_unavailable')
for pair in policy['cohort']:
    if Company.all_objects.get(pk=pair['workspace_id']).owner_id != pair['owner_id']:
        raise RuntimeError('owner_binding_changed')
import requests
with requests.Session() as session:
    session.trust_env = False
    session.headers['Authorization'] = 'Bearer ' + settings.PLATFORM_WHATSAPP_ACCESS_TOKEN
    def get(asset, params):
        response = session.get('https://graph.facebook.com/' + settings.PLATFORM_WHATSAPP_API_VERSION + '/' + asset,
            params=params, timeout=(5, 20), allow_redirects=False)
        if response.status_code != 200:
            raise RuntimeError('provider_readiness_unavailable')
        value = response.json()
        if value.get('error'):
            raise RuntimeError('provider_readiness_unavailable')
        return value
    health = get(settings.PLATFORM_WHATSAPP_PHONE_ID, {'fields': 'health_status'})['health_status']
    if health.get('can_send_message') != 'AVAILABLE' or any(
        entity.get('can_send_message') != 'AVAILABLE' for entity in health.get('entities', [])):
        raise RuntimeError('sender_unavailable')
    for purpose, expected in binding['templates'].items():
        mapping = template_mapping(purpose, TEMPLATE_REVISION)
        if mapping != {key: expected[key] for key in ('name', 'language', 'revision', 'approved')}:
            raise RuntimeError('template_binding_changed')
        result = get(settings.PLATFORM_WHATSAPP_WABA_ID + '/message_templates', {
            'name': expected['name'], 'fields': 'id,name,status,language,category,components', 'limit': 100})
        matches = [row for row in result.get('data', []) if row.get('id') == expected['id']
            and row.get('name') == expected['name'] and row.get('language') == expected['language']]
        if len(matches) != 1:
            raise RuntimeError('template_unavailable')
        row = matches[0]
        if row.get('status') != 'APPROVED' or row.get('category') != 'UTILITY' or len(row.get('components', [])) != 1:
            raise RuntimeError('template_not_approved_utility_body')
        body = row['components'][0]
        if body.get('type') != 'BODY' or body.get('text') != expected['body']:
            raise RuntimeError('template_content_changed')
if not check:
    if source['workspace_id'] not in {pair['workspace_id'] for pair in policy['cohort']}:
        raise RuntimeError('source_outside_cohort')
    call_command('dispatch_reviewed_whatsapp_service', **source)
print(json.dumps({'readiness_passed': True, 'check_only': check}))
"""


def read_binding(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if set(value) != {
        "image",
        "web_container",
        "network",
        "sender_fingerprint",
        "policy",
        "templates",
    }:
        raise ValueError("invalid_binding")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", value["image"]) or not re.fullmatch(
        r"[a-f0-9]{64}", value["sender_fingerprint"]
    ):
        raise ValueError("exact_release_binding_required")
    for key in ("web_container", "network"):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", value[key]):
            raise ValueError("invalid_runtime_binding")
    purposes = set(value["policy"]["purposes"])
    if (
        "service" not in purposes
        or not purposes <= {"setup", "trial", "paid", "ending", "service"}
        or set(value["templates"]) != {"service"}
        or not 1 <= len(value["policy"]["cohort"]) <= 3
    ):
        raise ValueError("service_scope_required")
    for template in value["templates"].values():
        if (
            set(template) != {"id", "name", "language", "revision", "approved", "body"}
            or template["approved"] is not True
        ):
            raise ValueError("approved_template_binding_required")
        if (
            not re.fullmatch(r"[0-9]{1,64}", template["id"])
            or not isinstance(template["body"], str)
            or not template["body"]
        ):
            raise ValueError("exact_provider_template_required")
    return value


def window_open(policy, now):
    start, end = (
        datetime.fromisoformat(policy[key]) for key in ("starts_at", "ends_at")
    )
    if start.tzinfo is None or end.tzinfo is None or start >= end:
        raise ValueError("dated_window_required")
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    return start <= now < end and time(9) <= local.time().replace(tzinfo=None) < time(
        18
    )


def runtime_environment(binding, live):
    if not live["State"]["Running"] or live["Image"] != binding["image"]:
        raise ValueError("running_image_changed")
    env = dict(item.split("=", 1) for item in live["Config"]["Env"])
    if (
        env.get("PLATFORM_WHATSAPP_ACCESS_TOKEN")
        or env.get("PLATFORM_WHATSAPP_DISPATCH_ENABLED", "false").lower() != "false"
        or json.loads(env.get("PLATFORM_WHATSAPP_PILOT", "{}")) != binding["policy"]
        or any("\n" in item or "\r" in item for item in env.values())
    ):
        raise ValueError("web_or_policy_binding_changed")
    return env


def main():
    import fcntl

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument(
        "--check",
        action="store_true",
        help="GET-only readiness; no source or attempt writes.",
    )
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
    if not args.check and not window_open(
        binding["policy"], datetime.now(ZoneInfo("Asia/Kolkata"))
    ):
        print(
            json.dumps({"window_open": False, "provider_requests": 0, "dispatches": 0})
        )
        return
    with Path("/run/lock/rokkad-whatsapp-service.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        live = json.loads(
            subprocess.check_output(["docker", "inspect", binding["web_container"]])
        )[0]
        env = runtime_environment(binding, live)
        token = (
            (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "sender-token")
            .read_text()
            .strip()
        )
        if not token or any(char.isspace() for char in token):
            raise ValueError("sender_credential_unavailable")
        with tempfile.TemporaryDirectory(prefix="rokkad-wa-service-") as temporary:
            envfile = Path(temporary) / "runtime.env"
            envfile.write_text(
                "\n".join(key + "=" + value for key, value in env.items()) + "\n"
            )
            envfile.chmod(0o600)
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-i",
                    "--name",
                    "rokkad-whatsapp-service-worker",
                    "--pull=never",
                    "--network",
                    binding["network"],
                    "--read-only",
                    "--tmpfs",
                    "/tmp:rw,noexec,nosuid,size=32m",
                    "--cap-drop",
                    "ALL",
                    "--security-opt",
                    "no-new-privileges",
                    "--memory",
                    "512m",
                    "--cpus",
                    "0.5",
                    "--env-file",
                    str(envfile),
                    "--volumes-from",
                    binding["web_container"] + ":ro",
                    "--entrypoint",
                    "python",
                    binding["image"],
                    "-c",
                    CHILD,
                ],
                input=json.dumps(
                    {
                        "binding": binding,
                        "check": args.check,
                        "token": token,
                        "source": source,
                    }
                ),
                text=True,
                capture_output=True,
                timeout=240,
            )
        token = None
        if result.returncode:
            raise RuntimeError("service_sender_stopped")
        for line in result.stdout.splitlines():
            # Only the known structured command reports leave the private child.
            try:
                report = json.loads(line)
            except ValueError:
                continue
            if isinstance(report, dict) and set(report) in (
                {"status", "first_attempt_only"},
                {"readiness_passed", "check_only"},
            ):
                print(json.dumps(report))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(
            json.dumps(
                {
                    "sender_completed": False,
                    "automatic_attempt_retry": False,
                    "diagnostics_withheld": True,
                }
            )
        )
        raise SystemExit(1) from None
