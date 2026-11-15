-- Drop DB Objects
-- NOTE: PostgreSQL DROP TRIGGER trg_orphan skipped; its table is unknown. Drop it manually.
DROP TRIGGER IF EXISTS trg_known ON USERS;
DROP VIEW IF EXISTS v_a;

-- Views

-- VIEW: v_a
CREATE VIEW v_a AS SELECT 1;

-- Triggers

-- TRIGGER: trg_known
CREATE TRIGGER trg_known BEFORE INSERT ON USERS
FOR EACH ROW EXECUTE FUNCTION fn_x();

-- TRIGGER: trg_orphan
CREATE TRIGGER trg_orphan BEFORE INSERT ON GONE
FOR EACH ROW EXECUTE FUNCTION fn_x();
