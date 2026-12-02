-- Phase 1 Migration: Create caption_generations table with strict constraints and RLS

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS public.caption_generations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NULL,
    input_mode TEXT NOT NULL CHECK (input_mode IN ('text', 'image', 'image_text')),
    description TEXT NULL,
    platforms TEXT[] NOT NULL CHECK (
        cardinality(platforms) >= 1
        AND platforms <@ ARRAY['instagram', 'linkedin', 'x']::TEXT[]
    ),
    generated_results JSONB NOT NULL,
    model_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index for chronological queries in future phases
CREATE INDEX IF NOT EXISTS idx_caption_generations_created_at
    ON public.caption_generations (created_at DESC);

-- Enable Row Level Security (no public SELECT or INSERT policies in Phase 1)
-- Privileged inserts are performed exclusively by the FastAPI backend using SUPABASE_SECRET_KEY.
ALTER TABLE public.caption_generations ENABLE ROW LEVEL SECURITY;
