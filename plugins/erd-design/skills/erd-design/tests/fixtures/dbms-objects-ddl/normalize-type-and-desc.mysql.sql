-- Functions

-- FUNCTION: fn_a
-- 앞
--
-- 뒤
DELIMITER //
CREATE FUNCTION fn_a() RETURNS VARCHAR(5)
RETURN '$$'
//
DELIMITER ;

-- Views

-- VIEW: v_a
CREATE VIEW v_a AS SELECT 1;
