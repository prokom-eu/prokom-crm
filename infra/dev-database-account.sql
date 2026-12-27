-- Konto aplikacji w bazie deweloperskiej i w CI (`make services`). Migracje mają osobne konto,
-- `prokom`, które jest właścicielem tabel i po migracji nadaje temu kontu prawa
-- (backend/core/database_account.py). Hasło jest celowo jawne, jak w compose.dev.yml.
DO $$
BEGIN
    CREATE ROLE prokom_app LOGIN PASSWORD 'prokom_app'; -- pragma: allowlist secret
EXCEPTION
    -- why: konto już jest albo właśnie zakłada je `make services` z innego worktree.
    WHEN duplicate_object OR unique_violation THEN NULL;
END
$$;
