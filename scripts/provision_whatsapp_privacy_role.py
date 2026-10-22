"""Explicit owner-only credential provisioning, never called by migrations or web.

No password is printed. Caller must keep this login out of web/worker environments.
Existing roles must already have exactly the required restricted attributes.
"""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def provision():
    if os.environ.get("DJANGO_SETTINGS_MODULE") != "django_project.settings.migration":
        raise RuntimeError("Owner-only migration settings required")
    import django

    django.setup()
    from django.db import connection, transaction
    from psycopg2 import sql

    role_name = "rokkad_whatsapp_privacy"
    role = sql.Identifier(role_name)
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(
            "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls, rolinherit FROM pg_roles WHERE rolname=%s",
            [role_name],
        )
        existing = cursor.fetchone()
        if existing is None:
            password = os.environ.get("DB_WHATSAPP_PRIVACY_PASSWORD")
            if not password:
                raise ValueError("Provide a separately held maintenance password")
            cursor.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT PASSWORD %s"
                ).format(role),
                [password],
            )
        elif existing != (True, False, False, False, False, False, False):
            raise ValueError("Existing privacy role requires independent review")
        cursor.execute(
            "SELECT 1 FROM pg_auth_members WHERE roleid=(SELECT oid FROM pg_roles WHERE rolname=%s) OR member=(SELECT oid FROM pg_roles WHERE rolname=%s)",
            [role_name, role_name],
        )
        if cursor.fetchone():
            raise ValueError(
                "Privacy authority must not be shared through role memberships"
            )
        cursor.execute(
            "SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relowner=(SELECT oid FROM pg_roles WHERE rolname=%s)",
            [role_name],
        )
        if cursor.fetchone():
            raise ValueError("Privacy credential must not own application objects")
        for table in (
            "orgs_company",
            "platform_whatsapp_delivery",
            "platform_whatsapp_privacyaction",
            "platform_whatsapp_privacyidentity",
        ):
            cursor.execute(
                "SELECT has_table_privilege(%s,%s,'UPDATE') OR has_table_privilege(%s,%s,'DELETE') OR has_table_privilege(%s,%s,'TRUNCATE')",
                [role_name, table, role_name, table, role_name, table],
            )
            if cursor.fetchone()[0]:
                raise ValueError(
                    "Unexpected broad privacy grants require independent review"
                )
        cursor.execute("SELECT current_database()")
        cursor.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                sql.Identifier(cursor.fetchone()[0]), role
            )
        )
        cursor.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
        grant_tables(cursor)
    connection.close()
    print(
        "Separate restricted WhatsApp privacy credential provisioned; outbound settings unchanged."
    )


def grant_tables(cursor):
    from psycopg2 import sql

    role = sql.Identifier("rokkad_whatsapp_privacy")
    tables = [
        "accounts_customuser",
        "orgs_company",
        "platform_whatsapp_contact",
        "platform_whatsapp_contactevent",
        "platform_whatsapp_consentevent",
        "platform_whatsapp_delivery",
        "platform_whatsapp_attempt",
        "platform_whatsapp_receiptlink",
        "platform_whatsapp_privacyaction",
        "platform_whatsapp_privacyidentity",
        "platform_whatsapp_privacyevent",
        "platform_whatsapp_suppression",
    ]
    for table in tables:
        cursor.execute(
            sql.SQL("GRANT SELECT ON {} TO {}").format(sql.Identifier(table), role)
        )
    cursor.execute(
        sql.SQL("GRANT UPDATE (id) ON orgs_company TO {}").format(role)
    )  # Row lock only; trigger rejects actual writes.
    cursor.execute(
        sql.SQL(
            "GRANT UPDATE (recipient_phone, workspace_name, redacted_at) ON platform_whatsapp_delivery TO {}"
        ).format(role)
    )
    cursor.execute(
        sql.SQL(
            "GRANT UPDATE (state, phone, revision, challenge_hash, challenge_expires_at, challenge_issued_at, verified_at, sender_fingerprint) ON platform_whatsapp_contact TO {}"
        ).format(role)
    )
    for table in (
        "platform_whatsapp_privacyaction",
        "platform_whatsapp_privacyevent",
        "platform_whatsapp_contactevent",
        "platform_whatsapp_suppression",
    ):
        cursor.execute(
            sql.SQL("GRANT INSERT ON {} TO {}").format(sql.Identifier(table), role)
        )
    for sequence in (
        "platform_whatsapp_contactevent_id_seq",
        "platform_whatsapp_suppression_id_seq",
    ):
        cursor.execute(
            sql.SQL("GRANT USAGE, SELECT ON SEQUENCE {} TO {}").format(
                sql.Identifier(sequence), role
            )
        )


if __name__ == "__main__":
    provision()
