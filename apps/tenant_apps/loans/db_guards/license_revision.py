"""Licence revision guards installed by Loans migration 0004."""


LICENSE_REVISION_GUARD_SQL = r"""
CREATE OR REPLACE FUNCTION loans_guard_license_revision_immutable()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Loan license revision evidence is immutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loans_license_revision_update_guard
BEFORE UPDATE ON loans_loanlicenserevision
FOR EACH ROW EXECUTE FUNCTION loans_guard_license_revision_immutable();

CREATE TRIGGER loans_license_revision_delete_guard
BEFORE DELETE ON loans_loanlicenserevision
FOR EACH ROW EXECUTE FUNCTION loans_guard_license_revision_immutable();
"""


LICENSE_REVISION_GUARD_REVERSE_SQL = r"""
DROP TRIGGER IF EXISTS loans_license_revision_delete_guard ON loans_loanlicenserevision;
DROP TRIGGER IF EXISTS loans_license_revision_update_guard ON loans_loanlicenserevision;
DROP FUNCTION IF EXISTS loans_guard_license_revision_immutable();
"""

