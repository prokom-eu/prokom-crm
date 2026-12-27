from django.db import migrations

# why: per statement, so it also stops TRUNCATE and a change that matches no row.
FORWARD = """
CREATE FUNCTION core_events_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'core_events_event is append-only: % refused', TG_OP;
END
$$;
CREATE TRIGGER event_append_only
    BEFORE UPDATE OR DELETE OR TRUNCATE ON core_events_event
    FOR EACH STATEMENT EXECUTE FUNCTION core_events_append_only();
"""
BACKWARD = """
DROP TRIGGER event_append_only ON core_events_event;
DROP FUNCTION core_events_append_only();
"""


class Migration(migrations.Migration):
    dependencies = [("core_events", "0001_initial")]

    operations = [migrations.RunSQL(FORWARD, BACKWARD)]
