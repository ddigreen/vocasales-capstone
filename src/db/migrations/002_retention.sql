-- FR-18: an administrator sets how long recordings are kept. NULL means until a person deletes them.
ALTER TABLE teams ADD COLUMN retention_days integer CHECK (retention_days BETWEEN 1 AND 3650);
