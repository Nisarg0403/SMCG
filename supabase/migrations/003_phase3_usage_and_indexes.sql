-- Phase 3 Migration: Usage tracking table & additional query indexes

CREATE TABLE IF NOT EXISTS public.generation_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    client_ip_hash TEXT NULL,
    provider TEXT NOT NULL DEFAULT 'openrouter',
    model_name TEXT NOT NULL,
    input_mode TEXT NOT NULL,
    platforms TEXT[] NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success', 'partial_success', 'failed')),
    duration_ms INTEGER NULL,
    error_category TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_generation_usage_user_created
    ON public.generation_usage (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_generation_usage_ip_created
    ON public.generation_usage (client_ip_hash, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_saved_captions_generation_id
    ON public.saved_captions (generation_id);

CREATE INDEX IF NOT EXISTS idx_saved_captions_platform
    ON public.saved_captions (platform);

ALTER TABLE public.generation_usage ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own usage" ON public.generation_usage;
CREATE POLICY "Users can view own usage"
    ON public.generation_usage
    FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);
