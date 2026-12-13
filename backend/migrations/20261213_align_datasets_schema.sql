-- One-time migration: align the legacy datasets table with the current SQLAlchemy Dataset model.
-- Run against bic_db while the FastAPI backend is stopped.
-- The migration preserves existing dataset records and their user foreign-key relationship.

BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'user_id'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'owner_id'
    ) THEN
        ALTER TABLE public.datasets RENAME COLUMN user_id TO owner_id;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'original_filename'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'filename'
    ) THEN
        ALTER TABLE public.datasets RENAME COLUMN original_filename TO filename;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'row_count'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'rows'
    ) THEN
        ALTER TABLE public.datasets RENAME COLUMN row_count TO rows;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'column_count'
    ) AND NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'columns'
    ) THEN
        ALTER TABLE public.datasets RENAME COLUMN column_count TO columns;
    END IF;

    -- These legacy fields are not part of the current Dataset model.
    -- filename already preserves original_filename; file type is available from the file extension.
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'dataset_name'
    ) THEN
        ALTER TABLE public.datasets DROP COLUMN dataset_name;
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'datasets' AND column_name = 'file_type'
    ) THEN
        ALTER TABLE public.datasets DROP COLUMN file_type;
    END IF;
END
$$;

COMMIT;
