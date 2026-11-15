-- Functions

-- FUNCTION: fn_set_created
CREATE OR REPLACE FUNCTION fn_set_created() RETURNS trigger AS $$
BEGIN
  NEW.created := now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- FUNCTION: fn_one
CREATE OR REPLACE FUNCTION fn_one() RETURNS int AS $$ SELECT 1 $$ LANGUAGE sql;

-- Procedures

-- PROCEDURE: sp_noop
CREATE PROCEDURE sp_noop()
LANGUAGE sql
AS $$ SELECT 1 $$;

-- Views

-- VIEW: v_users
CREATE OR REPLACE VIEW v_users AS
SELECT * FROM USERS;

-- Triggers

-- TRIGGER: trg_users_bi
CREATE TRIGGER trg_users_bi BEFORE INSERT ON USERS
FOR EACH ROW EXECUTE FUNCTION fn_set_created();
