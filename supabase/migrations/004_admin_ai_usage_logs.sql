-- Phase 3 Admin Extension: AI Usage & Cost Tracking Table

CREATE TABLE IF NOT EXISTS public.ai_usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id TEXT NOT NULL,
    attempt_index INTEGER NOT NULL DEFAULT 1,
    user_id UUID NULL REFERENCES auth.users(id) ON DELETE SET NULL,
    generation_id TEXT NULL,
    model_name TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'openrouter',
    input_type TEXT NOT NULL CHECK (input_type IN ('text', 'image', 'image_description', 'video', 'video_description')),
    platforms TEXT[] NOT NULL,
    prompt_tokens INTEGER NULL,
    completion_tokens INTEGER NULL,
    total_tokens INTEGER NULL,
    cost_usd NUMERIC(12, 8) NULL,
    cost_is_actual BOOLEAN NOT NULL DEFAULT FALSE,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK (status IN ('success', 'failed')),
    fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
    error_category TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_ai_usage_logs_request_attempt
    ON public.ai_usage_logs (request_id, attempt_index);

CREATE INDEX IF NOT EXISTS idx_ai_usage_logs_created_at
    ON public.ai_usage_logs (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_usage_logs_model_name
    ON public.ai_usage_logs (model_name);

CREATE INDEX IF NOT EXISTS idx_ai_usage_logs_user_id
    ON public.ai_usage_logs (user_id);

CREATE INDEX IF NOT EXISTS idx_ai_usage_logs_status
    ON public.ai_usage_logs (status);

-- Strict RLS: No public or ordinary user access. Accessed only via backend SUPABASE_SECRET_KEY.
ALTER TABLE public.ai_usage_logs ENABLE ROW LEVEL SECURITY;
