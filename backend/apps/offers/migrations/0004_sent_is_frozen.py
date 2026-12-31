from django.db import migrations

# No field of a sent version may change. What still happens to the offer (its state, the variant
# that was taken, what the customer said) is kept in `offers_offer`.
# why no TRUNCATE here: the application has no right to it (docs/05 §3).
FORWARD = """
CREATE FUNCTION offers_version_is_frozen() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'offers: a sent version does not change, % refused', TG_OP;
END
$$;
CREATE TRIGGER offer_version_frozen
    BEFORE UPDATE OR DELETE ON offers_offerversion
    FOR EACH ROW WHEN (OLD.sent_at IS NOT NULL)
    EXECUTE FUNCTION offers_version_is_frozen();

CREATE FUNCTION offers_variant_is_frozen() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    -- Both rows, so nothing moves into a sent version or out of it.
    IF EXISTS (
        SELECT 1 FROM offers_offerversion
        WHERE sent_at IS NOT NULL AND id IN (OLD.version_id, NEW.version_id)
    ) THEN
        RAISE EXCEPTION 'offers: a sent version does not change, % of a variant refused', TG_OP;
    END IF;
    RETURN COALESCE(NEW, OLD);
END
$$;
CREATE TRIGGER offer_variant_frozen
    BEFORE INSERT OR UPDATE OR DELETE ON offers_offervariant
    FOR EACH ROW EXECUTE FUNCTION offers_variant_is_frozen();

CREATE FUNCTION offers_line_is_frozen() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM offers_offerversion version
        JOIN offers_offervariant variant ON variant.version_id = version.id
        WHERE version.sent_at IS NOT NULL AND variant.id IN (OLD.variant_id, NEW.variant_id)
    ) THEN
        RAISE EXCEPTION 'offers: a sent version does not change, % of a line refused', TG_OP;
    END IF;
    RETURN COALESCE(NEW, OLD);
END
$$;
CREATE TRIGGER offer_line_frozen
    BEFORE INSERT OR UPDATE OR DELETE ON offers_offerline
    FOR EACH ROW EXECUTE FUNCTION offers_line_is_frozen();
"""
BACKWARD = """
DROP TRIGGER offer_line_frozen ON offers_offerline;
DROP FUNCTION offers_line_is_frozen();
DROP TRIGGER offer_variant_frozen ON offers_offervariant;
DROP FUNCTION offers_variant_is_frozen();
DROP TRIGGER offer_version_frozen ON offers_offerversion;
DROP FUNCTION offers_version_is_frozen();
"""


class Migration(migrations.Migration):
    dependencies = [("offers", "0003_lifecycle")]

    operations = [migrations.RunSQL(FORWARD, BACKWARD)]
