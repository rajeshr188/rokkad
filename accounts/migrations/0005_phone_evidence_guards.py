from django.db import migrations


SQL = """
CREATE FUNCTION account_phone_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.phone_number IS DISTINCT FROM OLD.phone_number THEN NEW.phone_revision := OLD.phone_revision+1;
 ELSE NEW.phone_revision := OLD.phone_revision; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER account_phone_revision_guard BEFORE UPDATE ON accounts_userprofile
FOR EACH ROW EXECUTE FUNCTION account_phone_revision_guard();
CREATE FUNCTION account_phone_challenge_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Account phone evidence is retained'; END IF;
 IF TG_OP='UPDATE' THEN
  IF (NEW.id,NEW.user_id,NEW.phone,NEW.phone_revision,NEW.channel,NEW.code_digest,NEW.issued_at,NEW.expires_at)
  IS DISTINCT FROM (OLD.id,OLD.user_id,OLD.phone,OLD.phone_revision,OLD.channel,OLD.code_digest,OLD.issued_at,OLD.expires_at)
  THEN RAISE EXCEPTION 'Account phone challenge source is immutable'; END IF;
  IF NEW.guesses<OLD.guesses OR NEW.guesses>5 OR
    (OLD.verified_at IS NOT NULL AND (NEW.verified_at,NEW.guesses) IS DISTINCT FROM (OLD.verified_at,OLD.guesses))
  THEN RAISE EXCEPTION 'Account phone proof cannot be reset'; END IF;
  IF OLD.delivery_state<>'queued' AND NEW.delivery_state='queued' THEN RAISE EXCEPTION 'SMS claims cannot be retried'; END IF;
  IF OLD.claimed_at IS NOT NULL AND NEW.claimed_at IS DISTINCT FROM OLD.claimed_at THEN RAISE EXCEPTION 'SMS claim is immutable'; END IF;
 ELSE
  IF NOT EXISTS (SELECT 1 FROM accounts_userprofile p WHERE p.user_id=NEW.user_id AND p.phone_number=NEW.phone AND p.phone_revision=NEW.phone_revision)
  THEN RAISE EXCEPTION 'Account phone challenge requires the current personal number'; END IF;
 END IF;
 IF NEW.channel<>'SMS' OR NEW.guesses>5 OR NEW.expires_at<=NEW.issued_at OR
   (NEW.verified_at IS NOT NULL AND (NEW.verified_at<NEW.issued_at OR NEW.verified_at>NEW.expires_at))
 THEN RAISE EXCEPTION 'Invalid account phone challenge'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER account_phone_challenge_guard BEFORE INSERT OR UPDATE OR DELETE ON accounts_accountphonechallenge
FOR EACH ROW EXECUTE FUNCTION account_phone_challenge_guard();
"""


def prevent_populated_reverse(apps, schema_editor):
    if apps.get_model("accounts", "AccountPhoneChallenge").objects.exists():
        raise RuntimeError("Retained account phone evidence blocks schema downgrade")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0004_userprofile_phone_revision_and_more")]
    operations = [migrations.RunSQL(SQL, """
DROP TRIGGER account_phone_challenge_guard ON accounts_accountphonechallenge;
DROP FUNCTION account_phone_challenge_guard();
DROP TRIGGER account_phone_revision_guard ON accounts_userprofile;
DROP FUNCTION account_phone_revision_guard();
"""), migrations.RunPython(migrations.RunPython.noop, prevent_populated_reverse)]
