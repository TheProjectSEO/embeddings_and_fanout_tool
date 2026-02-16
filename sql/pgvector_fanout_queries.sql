-- ============================================================================
-- AI RPC Functions Migration
-- Vector similarity search functions for AI features
-- ============================================================================
-- This migration creates RPC functions for:
-- 1. Roommate matching (vector similarity)
-- 2. Peer support matching (vector similarity)
-- 3. Training document search (vector similarity)
-- ============================================================================

-- Enable pgvector extension if not already enabled
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================================
-- SECTION 1: ROOMMATE MATCHING
-- ============================================================================

/**
 * Find compatible roommates based on profile embedding similarity
 *
 * @param query_embedding - The embedding vector of the patient seeking a roommate
 * @param p_site_id - Filter to same site
 * @param exclude_profile_id - Exclude the querying patient's own profile
 * @param match_limit - Maximum number of matches to return
 * @returns Table of matching profiles with similarity scores
 */
CREATE OR REPLACE FUNCTION match_roommates(
    query_embedding vector(1536),
    p_site_id UUID,
    exclude_profile_id UUID DEFAULT NULL,
    match_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    profile_id UUID,
    lead_id UUID,
    age INTEGER,
    gender TEXT,
    primary_substance TEXT,
    recovery_stage TEXT,
    sleep_schedule TEXT,
    noise_tolerance TEXT,
    cleanliness_level TEXT,
    interests TEXT[],
    hobbies TEXT[],
    roommate_preferences JSONB,
    days_sober INTEGER,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        p.id AS profile_id,
        p.lead_id,
        p.age,
        p.gender,
        p.primary_substance,
        p.recovery_stage,
        p.sleep_schedule,
        p.noise_tolerance,
        p.cleanliness_level,
        p.interests,
        p.hobbies,
        p.roommate_preferences,
        p.days_sober,
        1 - (p.profile_embedding <=> query_embedding) AS similarity_score
    FROM ai_patient_profiles p
    WHERE p.site_id = p_site_id
        AND p.seeking_roommate = true
        AND p.profile_embedding IS NOT NULL
        AND (exclude_profile_id IS NULL OR p.id != exclude_profile_id)
    ORDER BY p.profile_embedding <=> query_embedding
    LIMIT match_limit;
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION match_roommates TO authenticated;

-- ============================================================================
-- SECTION 2: PEER SUPPORT MATCHING
-- ============================================================================

/**
 * Find compatible peer support matches based on profile similarity
 * Peer matches prioritize shared experiences and recovery journey
 *
 * @param query_embedding - The embedding vector of the patient seeking peer support
 * @param p_site_id - Filter to same site
 * @param exclude_profile_id - Exclude the querying patient's own profile
 * @param match_limit - Maximum number of matches to return
 * @returns Table of matching profiles with similarity scores
 */
CREATE OR REPLACE FUNCTION match_peers(
    query_embedding vector(1536),
    p_site_id UUID,
    exclude_profile_id UUID DEFAULT NULL,
    match_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    profile_id UUID,
    lead_id UUID,
    age INTEGER,
    gender TEXT,
    primary_substance TEXT,
    substances_used TEXT[],
    recovery_stage TEXT,
    meeting_preference TEXT,
    interests TEXT[],
    hobbies TEXT[],
    personality_traits TEXT[],
    peer_preferences JSONB,
    days_sober INTEGER,
    sobriety_date DATE,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        p.id AS profile_id,
        p.lead_id,
        p.age,
        p.gender,
        p.primary_substance,
        p.substances_used,
        p.recovery_stage,
        p.meeting_preference,
        p.interests,
        p.hobbies,
        p.personality_traits,
        p.peer_preferences,
        p.days_sober,
        p.sobriety_date,
        1 - (p.profile_embedding <=> query_embedding) AS similarity_score
    FROM ai_patient_profiles p
    WHERE p.site_id = p_site_id
        AND p.seeking_peer_support = true
        AND p.profile_embedding IS NOT NULL
        AND (exclude_profile_id IS NULL OR p.id != exclude_profile_id)
    ORDER BY p.profile_embedding <=> query_embedding
    LIMIT match_limit;
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION match_peers TO authenticated;

-- ============================================================================
-- SECTION 3: TRAINING DOCUMENT SEARCH
-- ============================================================================

/**
 * Search training documents by semantic similarity
 * Used by Staff Training Assistant for SOP/policy Q&A
 *
 * @param query_embedding - The embedding vector of the search query
 * @param p_organization_id - Filter to organization's documents
 * @param p_category - Optional category filter
 * @param match_limit - Maximum number of documents to return
 * @param similarity_threshold - Minimum similarity score (0-1)
 * @returns Table of matching documents with similarity scores
 */
CREATE OR REPLACE FUNCTION search_training_documents(
    query_embedding vector(1536),
    p_organization_id UUID,
    p_category TEXT DEFAULT NULL,
    match_limit INTEGER DEFAULT 5,
    similarity_threshold FLOAT DEFAULT 0.5
)
RETURNS TABLE (
    document_id UUID,
    title TEXT,
    category TEXT,
    tags TEXT[],
    content TEXT,
    file_url TEXT,
    file_type TEXT,
    version INTEGER,
    updated_at TIMESTAMPTZ,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        d.id AS document_id,
        d.title,
        d.category,
        d.tags,
        d.content,
        d.file_url,
        d.file_type,
        d.version,
        d.updated_at,
        1 - (d.content_embedding <=> query_embedding) AS similarity_score
    FROM ai_training_documents d
    WHERE d.organization_id = p_organization_id
        AND d.is_active = true
        AND d.content_embedding IS NOT NULL
        AND (p_category IS NULL OR d.category = p_category)
        AND 1 - (d.content_embedding <=> query_embedding) >= similarity_threshold
    ORDER BY d.content_embedding <=> query_embedding
    LIMIT match_limit;
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION search_training_documents TO authenticated;

-- ============================================================================
-- SECTION 4: UTILITY FUNCTIONS
-- ============================================================================

/**
 * Calculate compatibility score between two patient profiles
 * Combines vector similarity with rule-based scoring
 *
 * @param profile_a_id - First profile ID
 * @param profile_b_id - Second profile ID
 * @returns Compatibility score (0-100) with breakdown
 */
CREATE OR REPLACE FUNCTION calculate_compatibility_score(
    profile_a_id UUID,
    profile_b_id UUID
)
RETURNS TABLE (
    total_score FLOAT,
    embedding_similarity FLOAT,
    lifestyle_score FLOAT,
    recovery_score FLOAT,
    interest_overlap INTEGER,
    potential_conflicts TEXT[]
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    profile_a ai_patient_profiles%ROWTYPE;
    profile_b ai_patient_profiles%ROWTYPE;
    v_embedding_sim FLOAT;
    v_lifestyle_score FLOAT := 0;
    v_recovery_score FLOAT := 0;
    v_interest_overlap INTEGER := 0;
    v_conflicts TEXT[] := ARRAY[]::TEXT[];
BEGIN
    -- Fetch profiles
    SELECT * INTO profile_a FROM ai_patient_profiles WHERE id = profile_a_id;
    SELECT * INTO profile_b FROM ai_patient_profiles WHERE id = profile_b_id;

    IF profile_a IS NULL OR profile_b IS NULL THEN
        RETURN;
    END IF;

    -- Calculate embedding similarity (0-40 points)
    IF profile_a.profile_embedding IS NOT NULL AND profile_b.profile_embedding IS NOT NULL THEN
        v_embedding_sim := (1 - (profile_a.profile_embedding <=> profile_b.profile_embedding)) * 40;
    ELSE
        v_embedding_sim := 20; -- Default if embeddings not available
    END IF;

    -- Calculate lifestyle compatibility (0-30 points)
    -- Sleep schedule match
    IF profile_a.sleep_schedule = profile_b.sleep_schedule THEN
        v_lifestyle_score := v_lifestyle_score + 10;
    ELSIF profile_a.sleep_schedule = 'flexible' OR profile_b.sleep_schedule = 'flexible' THEN
        v_lifestyle_score := v_lifestyle_score + 5;
    ELSE
        v_conflicts := array_append(v_conflicts, 'Different sleep schedules');
    END IF;

    -- Noise tolerance match
    IF profile_a.noise_tolerance = profile_b.noise_tolerance THEN
        v_lifestyle_score := v_lifestyle_score + 10;
    ELSIF profile_a.noise_tolerance = 'moderate' OR profile_b.noise_tolerance = 'moderate' THEN
        v_lifestyle_score := v_lifestyle_score + 5;
    ELSE
        v_conflicts := array_append(v_conflicts, 'Different noise tolerance levels');
    END IF;

    -- Cleanliness match
    IF profile_a.cleanliness_level = profile_b.cleanliness_level THEN
        v_lifestyle_score := v_lifestyle_score + 10;
    ELSIF profile_a.cleanliness_level = 'moderate' OR profile_b.cleanliness_level = 'moderate' THEN
        v_lifestyle_score := v_lifestyle_score + 5;
    ELSE
        v_conflicts := array_append(v_conflicts, 'Different cleanliness expectations');
    END IF;

    -- Calculate recovery compatibility (0-20 points)
    -- Same recovery stage
    IF profile_a.recovery_stage = profile_b.recovery_stage THEN
        v_recovery_score := v_recovery_score + 10;
    ELSIF (profile_a.recovery_stage IN ('stable', 'maintenance') AND profile_b.recovery_stage IN ('stable', 'maintenance'))
       OR (profile_a.recovery_stage IN ('early', 'developing') AND profile_b.recovery_stage IN ('early', 'developing')) THEN
        v_recovery_score := v_recovery_score + 5;
    END IF;

    -- Similar sobriety time (within 90 days)
    IF ABS(COALESCE(profile_a.days_sober, 0) - COALESCE(profile_b.days_sober, 0)) <= 90 THEN
        v_recovery_score := v_recovery_score + 10;
    ELSIF ABS(COALESCE(profile_a.days_sober, 0) - COALESCE(profile_b.days_sober, 0)) <= 180 THEN
        v_recovery_score := v_recovery_score + 5;
    END IF;

    -- Calculate interest overlap (0-10 points)
    SELECT COUNT(*) INTO v_interest_overlap
    FROM (
        SELECT unnest(profile_a.interests)
        INTERSECT
        SELECT unnest(profile_b.interests)
    ) shared;

    RETURN QUERY SELECT
        LEAST(v_embedding_sim + v_lifestyle_score + v_recovery_score + LEAST(v_interest_overlap * 2, 10), 100)::FLOAT,
        v_embedding_sim,
        v_lifestyle_score,
        v_recovery_score,
        v_interest_overlap,
        v_conflicts;
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION calculate_compatibility_score TO authenticated;

/**
 * Get profile by lead_id
 * Helper function for matching service
 */
CREATE OR REPLACE FUNCTION get_patient_profile_by_lead(
    p_lead_id UUID
)
RETURNS ai_patient_profiles
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    result ai_patient_profiles%ROWTYPE;
BEGIN
    SELECT * INTO result
    FROM ai_patient_profiles
    WHERE lead_id = p_lead_id
    LIMIT 1;

    RETURN result;
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION get_patient_profile_by_lead TO authenticated;

-- ============================================================================
-- SECTION 5: INDEXES FOR VECTOR SIMILARITY SEARCH
-- ============================================================================

-- Create IVFFlat index for patient profile embeddings
-- IVFFlat is good for approximate nearest neighbor search with moderate dataset sizes
CREATE INDEX IF NOT EXISTS idx_patient_profiles_embedding
ON ai_patient_profiles
USING ivfflat (profile_embedding vector_cosine_ops)
WITH (lists = 100);

-- Create IVFFlat index for training document embeddings
CREATE INDEX IF NOT EXISTS idx_training_docs_embedding
ON ai_training_documents
USING ivfflat (content_embedding vector_cosine_ops)
WITH (lists = 100);

-- ============================================================================
-- SECTION 6: ANALYTICS HELPERS
-- ============================================================================

/**
 * Get matching statistics for a site
 * Used for admin dashboard
 */
CREATE OR REPLACE FUNCTION get_matching_stats(
    p_site_id UUID
)
RETURNS TABLE (
    total_profiles INTEGER,
    seeking_roommate INTEGER,
    seeking_peer INTEGER,
    total_matches INTEGER,
    active_matches INTEGER,
    successful_matches INTEGER,
    avg_compatibility_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        (SELECT COUNT(*)::INTEGER FROM ai_patient_profiles WHERE site_id = p_site_id),
        (SELECT COUNT(*)::INTEGER FROM ai_patient_profiles WHERE site_id = p_site_id AND seeking_roommate = true),
        (SELECT COUNT(*)::INTEGER FROM ai_patient_profiles WHERE site_id = p_site_id AND seeking_peer_support = true),
        (SELECT COUNT(*)::INTEGER FROM ai_patient_matches WHERE site_id = p_site_id),
        (SELECT COUNT(*)::INTEGER FROM ai_patient_matches WHERE site_id = p_site_id AND status = 'active'),
        (SELECT COUNT(*)::INTEGER FROM ai_patient_matches WHERE site_id = p_site_id AND status IN ('active', 'ended') AND end_reason IS NULL OR end_reason = 'completed'),
        (SELECT AVG(compatibility_score)::FLOAT FROM ai_patient_matches WHERE site_id = p_site_id AND compatibility_score IS NOT NULL);
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION get_matching_stats TO authenticated;

/**
 * Get training assistant usage stats for an organization
 */
CREATE OR REPLACE FUNCTION get_training_stats(
    p_organization_id UUID
)
RETURNS TABLE (
    total_documents INTEGER,
    active_documents INTEGER,
    total_chats INTEGER,
    total_messages INTEGER,
    unique_users INTEGER,
    most_referenced_docs JSONB
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        (SELECT COUNT(*)::INTEGER FROM ai_training_documents WHERE organization_id = p_organization_id),
        (SELECT COUNT(*)::INTEGER FROM ai_training_documents WHERE organization_id = p_organization_id AND is_active = true),
        (SELECT COUNT(*)::INTEGER FROM ai_training_chats WHERE organization_id = p_organization_id),
        (SELECT COALESCE(SUM(total_messages), 0)::INTEGER FROM ai_training_chats WHERE organization_id = p_organization_id),
        (SELECT COUNT(DISTINCT user_id)::INTEGER FROM ai_training_chats WHERE organization_id = p_organization_id),
        (
            SELECT COALESCE(jsonb_agg(doc_refs), '[]'::JSONB)
            FROM (
                SELECT jsonb_build_object('id', d.id, 'title', d.title, 'count', ref_count) as doc_refs
                FROM ai_training_documents d
                JOIN (
                    SELECT unnest(documents_referenced) as doc_id, COUNT(*) as ref_count
                    FROM ai_training_chats
                    WHERE organization_id = p_organization_id
                    GROUP BY unnest(documents_referenced)
                ) refs ON refs.doc_id = d.id
                ORDER BY ref_count DESC
                LIMIT 5
            ) top_docs
        );
END;
$$;

-- Grant execute permission
GRANT EXECUTE ON FUNCTION get_training_stats TO authenticated;

-- ============================================================================
-- SECTION 7: COMMENTS FOR DOCUMENTATION
-- ============================================================================

COMMENT ON FUNCTION match_roommates IS 'Find compatible roommates using vector similarity search on patient profile embeddings';
COMMENT ON FUNCTION match_peers IS 'Find compatible peer support matches using vector similarity search';
COMMENT ON FUNCTION search_training_documents IS 'Search training documents/SOPs using semantic similarity';
COMMENT ON FUNCTION calculate_compatibility_score IS 'Calculate detailed compatibility score between two patient profiles';
COMMENT ON FUNCTION get_patient_profile_by_lead IS 'Helper to retrieve patient profile by lead_id';
COMMENT ON FUNCTION get_matching_stats IS 'Get matching statistics for admin dashboard';
COMMENT ON FUNCTION get_training_stats IS 'Get training assistant usage statistics';

-- ============================================================================
-- SECTION 8: GENERIC PROFILE MATCHING (DOMAIN-AGNOSTIC)
-- ============================================================================

/**
 * Generic profile matching function for any domain
 *
 * This function provides domain-agnostic profile matching that works across
 * any industry (healthcare, e-commerce, real estate, education, etc.).
 * Returns full profile data as JSONB for flexible client-side processing.
 *
 * @param query_embedding - The embedding vector to match against
 * @param p_filter_value - Value for the filter field (e.g., site_id, organization_id)
 * @param p_filter_field - Name of the field to filter by (defaults to 'site_id')
 * @param p_match_status_field - Name of the boolean field indicating matching status
 * @param exclude_profile_id - Profile ID to exclude from results
 * @param match_limit - Maximum number of matches to return
 * @returns Table with profile_id, entity_id, full profile data as JSONB, and similarity score
 */
CREATE OR REPLACE FUNCTION match_profiles(
    query_embedding vector(1536),
    p_filter_value UUID,
    p_filter_field TEXT DEFAULT 'site_id',
    p_match_status_field TEXT DEFAULT 'seeking_match',
    exclude_profile_id UUID DEFAULT NULL,
    match_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    profile_id UUID,
    entity_id UUID,
    profile_data JSONB,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    -- Validate filter field name to prevent SQL injection
    IF p_filter_field !~ '^[a-zA-Z_][a-zA-Z0-9_]*$' THEN
        RAISE EXCEPTION 'Invalid filter field name: %', p_filter_field;
    END IF;

    IF p_match_status_field !~ '^[a-zA-Z_][a-zA-Z0-9_]*$' THEN
        RAISE EXCEPTION 'Invalid match status field name: %', p_match_status_field;
    END IF;

    RETURN QUERY EXECUTE format(
        'SELECT
            id AS profile_id,
            COALESCE(lead_id, entity_id) AS entity_id,
            to_jsonb(p.*) AS profile_data,
            (1 - (profile_embedding <=> $1))::FLOAT AS similarity_score
         FROM ai_profiles p
         WHERE %I = $2
           AND %I = true
           AND profile_embedding IS NOT NULL
           AND ($3 IS NULL OR id != $3)
         ORDER BY profile_embedding <=> $1
         LIMIT $4',
        p_filter_field,
        p_match_status_field
    )
    USING query_embedding, p_filter_value, exclude_profile_id, match_limit;
END;
$$;

GRANT EXECUTE ON FUNCTION match_profiles TO authenticated;

COMMENT ON FUNCTION match_profiles IS 'Generic domain-agnostic profile matching - returns full profile as JSONB for flexible processing';

-- ============================================================================
-- BACKWARD COMPATIBILITY WRAPPERS
-- ============================================================================

/**
 * Legacy roommate matching function - wraps match_profiles()
 * Maintained for backward compatibility with existing addiction treatment code
 */
CREATE OR REPLACE FUNCTION match_roommates_legacy(
    query_embedding vector(1536),
    p_site_id UUID,
    exclude_profile_id UUID DEFAULT NULL,
    match_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    profile_id UUID,
    lead_id UUID,
    age INTEGER,
    gender TEXT,
    primary_substance TEXT,
    recovery_stage TEXT,
    sleep_schedule TEXT,
    noise_tolerance TEXT,
    cleanliness_level TEXT,
    interests TEXT[],
    hobbies TEXT[],
    roommate_preferences JSONB,
    days_sober INTEGER,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        mp.profile_id,
        (mp.profile_data->>'lead_id')::UUID AS lead_id,
        (mp.profile_data->>'age')::INTEGER AS age,
        mp.profile_data->>'gender' AS gender,
        mp.profile_data->>'primary_substance' AS primary_substance,
        mp.profile_data->>'recovery_stage' AS recovery_stage,
        mp.profile_data->>'sleep_schedule' AS sleep_schedule,
        mp.profile_data->>'noise_tolerance' AS noise_tolerance,
        mp.profile_data->>'cleanliness_level' AS cleanliness_level,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'interests')) AS interests,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'hobbies')) AS hobbies,
        (mp.profile_data->'roommate_preferences')::JSONB AS roommate_preferences,
        (mp.profile_data->>'days_sober')::INTEGER AS days_sober,
        mp.similarity_score
    FROM match_profiles(
        query_embedding,
        p_site_id,
        'site_id',
        'seeking_roommate',
        exclude_profile_id,
        match_limit
    ) mp;
END;
$$;

COMMENT ON FUNCTION match_roommates_legacy IS 'Legacy function - wraps match_profiles() with addiction treatment schema for backward compatibility';

/**
 * Legacy peer matching function - wraps match_profiles()
 * Maintained for backward compatibility with existing addiction treatment code
 */
CREATE OR REPLACE FUNCTION match_peers_legacy(
    query_embedding vector(1536),
    p_site_id UUID,
    exclude_profile_id UUID DEFAULT NULL,
    match_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    profile_id UUID,
    lead_id UUID,
    age INTEGER,
    gender TEXT,
    primary_substance TEXT,
    substances_used TEXT[],
    recovery_stage TEXT,
    meeting_preference TEXT,
    interests TEXT[],
    hobbies TEXT[],
    personality_traits TEXT[],
    peer_preferences JSONB,
    days_sober INTEGER,
    sobriety_date DATE,
    similarity_score FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    RETURN QUERY
    SELECT
        mp.profile_id,
        (mp.profile_data->>'lead_id')::UUID AS lead_id,
        (mp.profile_data->>'age')::INTEGER AS age,
        mp.profile_data->>'gender' AS gender,
        mp.profile_data->>'primary_substance' AS primary_substance,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'substances_used')) AS substances_used,
        mp.profile_data->>'recovery_stage' AS recovery_stage,
        mp.profile_data->>'meeting_preference' AS meeting_preference,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'interests')) AS interests,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'hobbies')) AS hobbies,
        ARRAY(SELECT jsonb_array_elements_text(mp.profile_data->'personality_traits')) AS personality_traits,
        (mp.profile_data->'peer_preferences')::JSONB AS peer_preferences,
        (mp.profile_data->>'days_sober')::INTEGER AS days_sober,
        (mp.profile_data->>'sobriety_date')::DATE AS sobriety_date,
        mp.similarity_score
    FROM match_profiles(
        query_embedding,
        p_site_id,
        'site_id',
        'seeking_peer_support',
        exclude_profile_id,
        match_limit
    ) mp;
END;
$$;

COMMENT ON FUNCTION match_peers_legacy IS 'Legacy function - wraps match_profiles() with addiction treatment schema for backward compatibility';
