-- EcoStitch Database Migration (Step 3: Preprocessing Pipeline)
-- Run this in your Supabase SQL Editor: https://supabase.com/dashboard/project/pxwzpklkpbiycslxytqm/sql

-- 1. Add preprocessing result columns to the existing garments table
ALTER TABLE garments
ADD COLUMN IF NOT EXISTS cutout_image_url TEXT,
ADD COLUMN IF NOT EXISTS reference_object_detected BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS reference_object_pixel_diameter NUMERIC,
ADD COLUMN IF NOT EXISTS error_message TEXT;

-- 2. Optional: Add an index on status for quick lookups
CREATE INDEX IF NOT EXISTS idx_garments_status ON garments(status);

-- Comments on new columns:
COMMENT ON COLUMN garments.cutout_image_url IS 'Supabase Storage path to the background-removed PNG cutout of the garment';
COMMENT ON COLUMN garments.reference_object_detected IS 'True if a circular coin reference object was detected in frame by OpenCV';
COMMENT ON COLUMN garments.reference_object_pixel_diameter IS 'Measured pixel diameter of the detected reference coin object';
COMMENT ON COLUMN garments.error_message IS 'Detailed error message if preprocessing failed';
-- ============================================================================
-- STEP 4: Garment Type + Size Selection
-- ============================================================================
ALTER TABLE garments
ADD COLUMN IF NOT EXISTS garment_type TEXT,
ADD COLUMN IF NOT EXISTS size_label TEXT;

COMMENT ON COLUMN garments.garment_type IS 'User-selected garment type (t_shirt, sweater, pants, jeans, maxi_dress)';
COMMENT ON COLUMN garments.size_label IS 'User-selected size label (e.g. S, M, L, XL, XXL, XS)';

-- ============================================================================
-- STEP 5: Panels Decomposition & AI Mockup Generation
-- ============================================================================
-- 1. Add computed_panels and ai_mockup_path columns to garments table
ALTER TABLE garments
ADD COLUMN IF NOT EXISTS computed_panels JSONB,
ADD COLUMN IF NOT EXISTS ai_mockup_path TEXT;

COMMENT ON COLUMN garments.computed_panels IS 'Deterministic pattern decomposition panels JSON with cm and in measurements';
COMMENT ON COLUMN garments.ai_mockup_path IS 'Storage path to the generated AI mockup PNG';

-- 2. Create mockup_pairs table to log garment photos, overlays, and resulting mockups
CREATE TABLE IF NOT EXISTS mockup_pairs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    garment_id UUID REFERENCES garments(id) ON DELETE CASCADE,
    photo_path TEXT NOT NULL,
    overlay_path TEXT NOT NULL,
    mockup_path TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_mockup_pairs_garment_id ON mockup_pairs(garment_id);

-- 3. Enable Row-Level Security (RLS) on mockup_pairs
-- With no public policies, access is restricted exclusively to the backend service_role key (which bypasses RLS).
ALTER TABLE mockup_pairs ENABLE ROW LEVEL SECURITY;

-- Optional: If client-side access is ever required for users to view their own mockup history:
-- CREATE POLICY "Users can view their own mockup_pairs"
--     ON mockup_pairs
--     FOR SELECT
--     USING (
--         EXISTS (
--             SELECT 1 FROM garments
--             WHERE garments.id = mockup_pairs.garment_id
--             AND garments.user_id = auth.uid()
--         )
--     );
