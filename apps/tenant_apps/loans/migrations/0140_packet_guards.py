from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("loans", "0139_packet_history")]
    operations = [
        migrations.RunSQL(
            """
CREATE OR REPLACE FUNCTION loans_validate_storage_location()
RETURNS trigger AS $$
DECLARE parent_level text; parent_workspace bigint;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.public_id IS DISTINCT FROM OLD.public_id THEN
        RAISE EXCEPTION 'storage public identity is immutable';
    END IF;
    IF NEW.level = 'BOX' AND NEW.parent_id IS NULL THEN RETURN NEW; END IF;
    IF NEW.level = 'BRANCH' THEN
        IF NEW.parent_id IS NOT NULL THEN RAISE EXCEPTION 'branch cannot have a parent'; END IF;
        RETURN NEW;
    END IF;
    IF NEW.parent_id IS NULL THEN RAISE EXCEPTION 'storage hierarchy cannot skip a parent'; END IF;
    SELECT level, workspace_id INTO parent_level, parent_workspace
      FROM loans_pawnstoragelocation WHERE id = NEW.parent_id;
    IF parent_workspace IS DISTINCT FROM NEW.workspace_id THEN
        RAISE EXCEPTION 'storage parent belongs to another workspace';
    END IF;
    IF (NEW.level = 'VAULT' AND parent_level <> 'BRANCH')
       OR (NEW.level = 'CABINET' AND parent_level <> 'VAULT')
       OR (NEW.level = 'BOX' AND parent_level <> 'CABINET')
       OR (NEW.level = 'SLOT' AND parent_level <> 'BOX') THEN
        RAISE EXCEPTION 'invalid storage hierarchy';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE OR REPLACE FUNCTION loans_verification_session_guard() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Physical-verification sessions cannot be deleted.';
    END IF;
    IF OLD.status <> 'OPEN' OR NEW.status <> 'COMPLETED'
       OR OLD.workspace_id <> NEW.workspace_id
       OR OLD.scope_location_id IS DISTINCT FROM NEW.scope_location_id
       OR OLD.scope_license_id IS DISTINCT FROM NEW.scope_license_id
       OR OLD.scope_series_id IS DISTINCT FROM NEW.scope_series_id
       OR OLD.public_id <> NEW.public_id
       OR OLD.started_by_id IS DISTINCT FROM NEW.started_by_id
       OR OLD.started_at <> NEW.started_at
       OR NEW.completed_at IS NULL THEN
        RAISE EXCEPTION 'Invalid physical-verification session mutation.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE FUNCTION loans_verify_count_scope() RETURNS trigger AS $$
BEGIN
    IF (NEW.scope_license_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM loans_loanlicense WHERE id=NEW.scope_license_id AND workspace_id=NEW.workspace_id
    )) OR (NEW.scope_series_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM loans_loanseries WHERE id=NEW.scope_series_id AND workspace_id=NEW.workspace_id
        AND license_id=NEW.scope_license_id
    )) OR (NEW.scope_location_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM loans_pawnstoragelocation WHERE id=NEW.scope_location_id AND workspace_id=NEW.workspace_id
    )) THEN RAISE EXCEPTION 'Invalid verification scope'; END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER loans_verify_count_scope_insert BEFORE INSERT ON loans_pawnphysicalverificationsession
FOR EACH ROW EXECUTE FUNCTION loans_verify_count_scope();
""",
            reverse_sql="""DROP TRIGGER loans_verify_count_scope_insert ON loans_pawnphysicalverificationsession;
DROP FUNCTION loans_verify_count_scope();
CREATE OR REPLACE FUNCTION loans_validate_storage_location()
RETURNS trigger AS $$
DECLARE parent_level text; parent_workspace bigint;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.public_id IS DISTINCT FROM OLD.public_id THEN
        RAISE EXCEPTION 'storage public identity is immutable';
    END IF;
    IF NEW.level = 'BRANCH' THEN
        IF NEW.parent_id IS NOT NULL THEN RAISE EXCEPTION 'branch cannot have a parent'; END IF;
        RETURN NEW;
    END IF;
    IF NEW.parent_id IS NULL THEN RAISE EXCEPTION 'storage hierarchy cannot skip a parent'; END IF;
    SELECT level, workspace_id INTO parent_level, parent_workspace
      FROM loans_pawnstoragelocation WHERE id = NEW.parent_id;
    IF parent_workspace IS DISTINCT FROM NEW.workspace_id THEN
        RAISE EXCEPTION 'storage parent belongs to another workspace';
    END IF;
    IF (NEW.level = 'VAULT' AND parent_level <> 'BRANCH')
       OR (NEW.level = 'CABINET' AND parent_level <> 'VAULT')
       OR (NEW.level = 'BOX' AND parent_level <> 'CABINET')
       OR (NEW.level = 'SLOT' AND parent_level <> 'BOX') THEN
        RAISE EXCEPTION 'invalid storage hierarchy';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE OR REPLACE FUNCTION loans_verification_session_guard() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Physical-verification sessions cannot be deleted.';
    END IF;
    IF OLD.status <> 'OPEN' OR NEW.status <> 'COMPLETED'
       OR OLD.workspace_id <> NEW.workspace_id
       OR OLD.scope_location_id <> NEW.scope_location_id
       OR OLD.public_id <> NEW.public_id
       OR OLD.started_by_id IS DISTINCT FROM NEW.started_by_id
       OR OLD.started_at <> NEW.started_at
       OR NEW.completed_at IS NULL THEN
        RAISE EXCEPTION 'Invalid physical-verification session mutation.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
""",
        )
    ]
