"""Pawn loan licence-link guards installed by Loans migration 0004."""


LICENSE_LINK_GUARD_SQL = r"""
CREATE OR REPLACE FUNCTION loans_guard_pawn_license_revision()
RETURNS trigger AS $$
DECLARE
    revision_license_id bigint;
BEGIN
    IF NEW.license_revision_id IS NOT NULL THEN
        SELECT license_id INTO revision_license_id
          FROM loans_loanlicenserevision
         WHERE id = NEW.license_revision_id;
        IF revision_license_id IS NULL OR revision_license_id <> NEW.license_id THEN
            RAISE EXCEPTION 'PawnLoan license revision must belong to its license';
        END IF;
    END IF;
    IF TG_OP = 'UPDATE'
       AND OLD.state <> 'DRAFT'
       AND NEW.license_revision_id IS DISTINCT FROM OLD.license_revision_id THEN
        RAISE EXCEPTION 'PawnLoan license revision is immutable after draft';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loans_pawn_license_revision_guard
BEFORE INSERT OR UPDATE OF license_id, license_revision_id
ON loans_pawnloan
FOR EACH ROW EXECUTE FUNCTION loans_guard_pawn_license_revision();
"""


LICENSE_LINK_GUARD_REVERSE_SQL = r"""
DROP TRIGGER IF EXISTS loans_pawn_license_revision_guard ON loans_pawnloan;
DROP FUNCTION IF EXISTS loans_guard_pawn_license_revision();
"""

