-- Phase 2 Migration: Extend caption_generations, add saved_captions & user_preferences, enforce user-scoped RLS
-- Rollback note: Drop saved_captions and user_preferences, drop added columns/policies if reverting to Phase 1.

-- ============================================================
-- 1. Extend public.caption_generations safely
-- ============================================================

-- Normalize legacy Phase 1 'image_text' values before updating CHECK constraint
UPDATE public.caption_generations
SET input_mode = 'image_description'
WHERE input_mode = 'image_text';

-- Drop existing input_mode check constraint dynamically if named automatically
DO $$
DECLARE
    constraint_name TEXT;
BEGIN
    SELECT con.conname INTO constraint_name
    FROM pg_constraint con
    JOIN pg_class rel ON rel.oid = con.conrelid
    JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'public'
      AND rel.relname = 'caption_generations'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) LIKE '%input_mode%';

    IF constraint_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE public.caption_generations DROP CONSTRAINT %I', constraint_name);
    END IF;
END $$;

ALTER TABLE public.caption_generations
    ADD CONSTRAINT caption_generations_input_mode_check
    CHECK (input_mode IN ('text', 'image', 'image_description', 'video', 'video_description'));

ALTER TABLE public.caption_generations
    ADD COLUMN IF NOT EXISTS media_type TEXT NOT NULL DEFAULT 'none'
    CHECK (media_type IN ('none', 'image', 'video'));

ALTER TABLE public.caption_generations
    ADD COLUMN IF NOT EXISTS media_summary TEXT NULL;

ALTER TABLE public.caption_generations
    ADD COLUMN IF NOT EXISTS generation_settings JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS idx_caption_generations_user_created
    ON public.caption_generations (user_id, created_at DESC);

ALTER TABLE public.caption_generations ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own generations" ON public.caption_generations;
CREATE POLICY "Users can view own generations"
    ON public.caption_generations
    FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own generations" ON public.caption_generations;
CREATE POLICY "Users can insert own generations"
    ON public.caption_generations
    FOR INSERT
    TO authenticated
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own generations" ON public.caption_generations;
CREATE POLICY "Users can update own generations"
    ON public.caption_generations
    FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can delete own generations" ON public.caption_generations;
CREATE POLICY "Users can delete own generations"
    ON public.caption_generations
    FOR DELETE
    TO authenticated
    USING (auth.uid() = user_id);

-- ============================================================
-- 2. Create public.saved_captions
-- ============================================================

CREATE TABLE IF NOT EXISTS public.saved_captions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    generation_id UUID NULL REFERENCES public.caption_generations(id) ON DELETE SET NULL,
    platform TEXT NOT NULL CHECK (platform IN ('instagram', 'linkedin', 'x')),
    caption_text TEXT NOT NULL CHECK (char_length(trim(caption_text)) > 0),
    hashtags JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_saved_captions_user_created
    ON public.saved_captions (user_id, created_at DESC);

CREATE UNIQUE INDEX IF NOT EXISTS idx_saved_captions_unique_per_user
    ON public.saved_captions (user_id, platform, md5(caption_text));

ALTER TABLE public.saved_captions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own saved captions" ON public.saved_captions;
CREATE POLICY "Users can view own saved captions"
    ON public.saved_captions
    FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own saved captions" ON public.saved_captions;
CREATE POLICY "Users can insert own saved captions"
    ON public.saved_captions
    FOR INSERT
    TO authenticated
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own saved captions" ON public.saved_captions;
CREATE POLICY "Users can update own saved captions"
    ON public.saved_captions
    FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can delete own saved captions" ON public.saved_captions;
CREATE POLICY "Users can delete own saved captions"
    ON public.saved_captions
    FOR DELETE
    TO authenticated
    USING (auth.uid() = user_id);

-- ============================================================
-- 3. Create public.user_preferences
-- ============================================================

CREATE TABLE IF NOT EXISTS public.user_preferences (
    user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    default_tone TEXT NOT NULL DEFAULT 'casual',
    default_language TEXT NOT NULL DEFAULT 'english',
    default_audience TEXT NOT NULL DEFAULT 'general',
    emoji_preference TEXT NOT NULL DEFAULT 'auto' CHECK (emoji_preference IN ('auto', 'yes', 'no')),
    caption_length TEXT NOT NULL DEFAULT 'medium' CHECK (caption_length IN ('short', 'medium', 'detailed')),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.user_preferences ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own preferences" ON public.user_preferences;
CREATE POLICY "Users can view own preferences"
    ON public.user_preferences
    FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own preferences" ON public.user_preferences;
CREATE POLICY "Users can insert own preferences"
    ON public.user_preferences
    FOR INSERT
    TO authenticated
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own preferences" ON public.user_preferences;
CREATE POLICY "Users can update own preferences"
    ON public.user_preferences
    FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can delete own preferences" ON public.user_preferences;
CREATE POLICY "Users can delete own preferences"
    ON public.user_preferences
    FOR DELETE
    TO authenticated
    USING (auth.uid() = user_id);
