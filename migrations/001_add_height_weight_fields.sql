-- Migration: Add height_cm, weight_kg fields and make max_hr required
-- Date: 2026-03-05

-- Add new columns to athletes table
ALTER TABLE athletes ADD COLUMN height_cm FLOAT;
ALTER TABLE athletes ADD COLUMN weight_kg FLOAT;

-- For existing data, you may want to set default values or update manually
-- Example: UPDATE athletes SET height_cm = 175.0, weight_kg = 70.0 WHERE height_cm IS NULL;

-- Make max_hr NOT NULL (only if all existing records have max_hr set)
-- ALTER TABLE athletes ALTER COLUMN max_hr SET NOT NULL;
