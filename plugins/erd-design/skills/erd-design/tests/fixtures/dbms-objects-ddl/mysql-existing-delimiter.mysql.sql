-- Procedures

-- PROCEDURE: sp_plain
DELIMITER $$
CREATE PROCEDURE sp_plain()
BEGIN
  SELECT 1;
END
$$
DELIMITER ;

-- PROCEDURE: sp_custom
DELIMITER //
CREATE PROCEDURE sp_custom()
BEGIN
  SELECT 2;
END //
DELIMITER ;

-- Triggers

-- TRIGGER: trg_lower
delimiter $$
CREATE TRIGGER trg_lower BEFORE DELETE ON USERS
FOR EACH ROW
BEGIN
  SET @d = 1;
END$$
delimiter ;
