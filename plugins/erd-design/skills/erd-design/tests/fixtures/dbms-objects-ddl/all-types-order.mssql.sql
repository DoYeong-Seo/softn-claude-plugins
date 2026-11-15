-- Functions

-- FUNCTION: fn_a
CREATE FUNCTION fn_a() RETURNS INT
RETURN 1;
GO

-- FUNCTION: fn_z
-- 첫 줄
--
-- 셋째 줄
CREATE FUNCTION fn_z() RETURNS INT
RETURN 26;
GO

-- Procedures

-- PROCEDURE: sp_close
-- 주문 마감
CREATE PROCEDURE sp_close()
BEGIN
  UPDATE orders SET closed = 1;
  SELECT ROW_COUNT();
END;
GO

-- Views

-- VIEW: v_b
-- 단일 줄 설명
CREATE VIEW v_b AS SELECT 1
GO

-- VIEW: v_a
CREATE VIEW v_a AS SELECT 2;
GO

-- Triggers

-- TRIGGER: trg_users_bi
CREATE TRIGGER trg_users_bi BEFORE INSERT ON USERS
FOR EACH ROW
BEGIN
  SET NEW.created = NOW();
END;
GO

-- TRIGGER: trg_orders_au
CREATE TRIGGER trg_orders_au AFTER UPDATE ON ORDERS
FOR EACH ROW
BEGIN
  SET @x = 1;
END
GO
