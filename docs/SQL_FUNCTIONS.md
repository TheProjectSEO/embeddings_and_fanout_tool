# SQL/pgvector Functions Reference

Complete reference for all pgvector fanout query functions in PostgreSQL/Supabase.

## Prerequisites

### Enable pgvector Extension

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### Vector Data Type

```sql
-- 1536 dimensions (text-embedding-3-small)
profile_embedding vector(1536)

-- 3072 dimensions (text-embedding-3-large)
profile_embedding vector(3072)
```

## Distance Operators

```sql
-- Cosine distance (1 - cosine similarity)
embedding1 <=> embedding2

-- L2 distance (Euclidean)
embedding1 <-> embedding2

-- Inner product (negative dot product)
embedding1 <#> embedding2
```

**Note**: For similarity search, use `<=>` (cosine distance). Smaller distance = more similar.

## Index Creation

### IVFFlat Index

```sql
-- Create index for fast approximate search
CREATE INDEX idx_embeddings
ON your_table
USING ivfflat (embedding_column vector_cosine_ops)
WITH (lists = 100);
```

**Parameters**:
- `lists`: Number of clusters (100-1000 for most use cases)
- Higher `lists` = faster index build, slower search
- Lower `lists` = slower index build, faster search
- Rule of thumb: `lists = rows / 1000`

### HNSW Index (Better for Large Datasets)

```sql
-- Create HNSW index (better accuracy, higher memory)
CREATE INDEX idx_embeddings_hnsw
ON your_table
USING hnsw (embedding_column vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

**Parameters**:
- `m`: Max connections per node (16 = good default)
- `ef_construction`: Index build quality (64-200)

## Core Functions

### 1. match_roommates

**Purpose**: Find compatible roommates based on profile similarity

**Signature**:
```sql
match_roommates(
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
```

**Usage**:
```sql
-- Basic usage
SELECT * FROM match_roommates(
    query_embedding := (
        SELECT profile_embedding
        FROM ai_patient_profiles
        WHERE id = 'patient-uuid'
    ),
    p_site_id := 'site-uuid'
);

-- With exclusion and custom limit
SELECT * FROM match_roommates(
    query_embedding := (SELECT profile_embedding FROM ai_patient_profiles WHERE id = 'patient-uuid'),
    p_site_id := 'site-uuid',
    exclude_profile_id := 'patient-uuid',  -- Exclude self
    match_limit := 5  -- Top 5 matches
)
WHERE similarity_score >= 0.7;  -- Only high similarity
```

**Result Example**:
```
profile_id  | age | gender | primary_substance | recovery_stage | similarity_score
------------|-----|--------|-------------------|----------------|------------------
abc-123     | 28  | Male   | Alcohol           | stable         | 0.8923
def-456     | 32  | Male   | Opioids           | developing     | 0.8456
```

### 2. match_peers

**Purpose**: Find compatible peer support matches

**Signature**:
```sql
match_peers(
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
```

**Usage**:
```sql
-- Find peer matches for group therapy
SELECT
    profile_id,
    age,
    primary_substance,
    recovery_stage,
    days_sober,
    similarity_score
FROM match_peers(
    query_embedding := (SELECT profile_embedding FROM ai_patient_profiles WHERE id = 'patient-uuid'),
    p_site_id := 'site-uuid',
    match_limit := 8
)
WHERE
    similarity_score >= 0.6
    AND recovery_stage IN ('stable', 'maintenance')  -- Only stable recovery
ORDER BY similarity_score DESC;
```

### 3. search_training_documents

**Purpose**: Semantic search for training documents/SOPs

**Signature**:
```sql
search_training_documents(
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
```

**Usage**:
```sql
-- Search for policy documents
SELECT
    title,
    category,
    similarity_score,
    file_url
FROM search_training_documents(
    query_embedding := (
        -- Embed the search query first (do this in your application code)
        SELECT embedding FROM query_embeddings WHERE query = 'medication administration protocol'
    ),
    p_organization_id := 'org-uuid',
    p_category := 'policies',  -- Filter by category
    match_limit := 10,
    similarity_threshold := 0.7  -- Higher threshold for precision
)
ORDER BY similarity_score DESC;

-- Search across all categories
SELECT
    title,
    category,
    tags,
    similarity_score
FROM search_training_documents(
    query_embedding := (SELECT embedding FROM query_embeddings WHERE query = 'emergency procedures'),
    p_organization_id := 'org-uuid',
    match_limit := 5
)
WHERE similarity_score >= 0.8;  -- Only highly relevant
```

### 4. calculate_compatibility_score

**Purpose**: Calculate detailed compatibility between two profiles (hybrid: vector + rules)

**Signature**:
```sql
calculate_compatibility_score(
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
```

**Usage**:
```sql
-- Get detailed compatibility breakdown
SELECT * FROM calculate_compatibility_score(
    profile_a_id := 'patient-1',
    profile_b_id := 'patient-2'
);
```

**Result Example**:
```
total_score | embedding_similarity | lifestyle_score | recovery_score | interest_overlap | potential_conflicts
------------|---------------------|-----------------|----------------|------------------|---------------------
85.5        | 35.2                | 25.0            | 15.0           | 3                | {"Different sleep schedules"}
```

**Score Breakdown**:
- **Total**: 0-100 (weighted sum of all factors)
- **Embedding Similarity**: 0-40 (vector similarity)
- **Lifestyle**: 0-30 (sleep, noise, cleanliness)
- **Recovery**: 0-20 (stage, sobriety time)
- **Interest Overlap**: 0-10 (shared interests × 2 points, max 10)

**Usage in Application**:
```sql
-- Find all high-compatibility pairs
WITH compatibility_matrix AS (
    SELECT
        a.id AS profile_a,
        b.id AS profile_b,
        (calculate_compatibility_score(a.id, b.id)).*
    FROM ai_patient_profiles a
    CROSS JOIN ai_patient_profiles b
    WHERE
        a.site_id = 'site-uuid'
        AND b.site_id = 'site-uuid'
        AND a.id < b.id  -- Avoid duplicates
        AND a.seeking_roommate = true
        AND b.seeking_roommate = true
)
SELECT *
FROM compatibility_matrix
WHERE total_score >= 70
ORDER BY total_score DESC;
```

### 5. match_content (Semantic Content Search)

**Purpose**: General semantic search across all content types

**Signature**:
```sql
match_content(
    query_embedding vector(1536),
    match_threshold FLOAT DEFAULT 0.5,
    match_count INTEGER DEFAULT 10,
    content_type_filter TEXT DEFAULT NULL
)
RETURNS TABLE (
    url TEXT,
    title TEXT,
    content_type TEXT,
    overall_quality_score FLOAT,
    similarity_score FLOAT
)
```

**Usage**:
```sql
-- Search all content
SELECT * FROM match_content(
    query_embedding := (SELECT embedding FROM search_queries WHERE query = 'cognitive behavioral therapy'),
    match_threshold := 0.6,
    match_count := 20
);

-- Filter by content type
SELECT * FROM match_content(
    query_embedding := (SELECT embedding FROM search_queries WHERE query = 'detox centers'),
    match_threshold := 0.7,
    match_count := 10,
    content_type_filter := 'location'  -- Only location pages
)
WHERE overall_quality_score >= 0.6;  -- Only high-quality content
```

## Utility Functions

### 6. get_matching_stats

**Purpose**: Get matching statistics for admin dashboard

**Signature**:
```sql
get_matching_stats(p_site_id UUID)
RETURNS TABLE (
    total_profiles INTEGER,
    seeking_roommate INTEGER,
    seeking_peer INTEGER,
    total_matches INTEGER,
    active_matches INTEGER,
    successful_matches INTEGER,
    avg_compatibility_score FLOAT
)
```

**Usage**:
```sql
SELECT * FROM get_matching_stats('site-uuid');
```

**Result Example**:
```
total_profiles | seeking_roommate | seeking_peer | total_matches | active_matches | successful_matches | avg_compatibility_score
---------------|------------------|--------------|---------------|----------------|--------------------|-----------------------
45             | 12               | 18           | 35            | 22             | 18                 | 78.5
```

### 7. get_training_stats

**Purpose**: Get training assistant usage statistics

**Signature**:
```sql
get_training_stats(p_organization_id UUID)
RETURNS TABLE (
    total_documents INTEGER,
    active_documents INTEGER,
    total_chats INTEGER,
    total_messages INTEGER,
    unique_users INTEGER,
    most_referenced_docs JSONB
)
```

**Usage**:
```sql
SELECT * FROM get_training_stats('org-uuid');
```

**Result**:
```json
{
  "total_documents": 145,
  "active_documents": 132,
  "total_chats": 567,
  "total_messages": 3421,
  "unique_users": 89,
  "most_referenced_docs": [
    {"id": "doc-1", "title": "Medication Administration Policy", "count": 234},
    {"id": "doc-2", "title": "Emergency Procedures", "count": 189},
    ...
  ]
}
```

### 8. get_patient_profile_by_lead

**Purpose**: Helper to retrieve profile by lead_id

**Signature**:
```sql
get_patient_profile_by_lead(p_lead_id UUID)
RETURNS ai_patient_profiles
```

**Usage**:
```sql
SELECT * FROM get_patient_profile_by_lead('lead-uuid');
```

## Advanced Queries

### Multi-Stage Matching

```sql
-- Stage 1: Vector similarity
WITH vector_matches AS (
    SELECT
        profile_id,
        similarity_score
    FROM match_roommates(
        query_embedding := (SELECT profile_embedding FROM ai_patient_profiles WHERE id = 'patient-uuid'),
        p_site_id := 'site-uuid',
        match_limit := 50  -- Get more candidates
    )
    WHERE similarity_score >= 0.6
),
-- Stage 2: Calculate detailed compatibility
compatibility_scores AS (
    SELECT
        vm.profile_id,
        vm.similarity_score,
        cs.*
    FROM vector_matches vm
    CROSS JOIN LATERAL calculate_compatibility_score(
        'patient-uuid',
        vm.profile_id
    ) cs
)
-- Stage 3: Filter and rank
SELECT
    p.*,
    cs.total_score,
    cs.embedding_similarity,
    cs.lifestyle_score,
    cs.recovery_score,
    cs.potential_conflicts
FROM compatibility_scores cs
JOIN ai_patient_profiles p ON p.id = cs.profile_id
WHERE
    cs.total_score >= 70
    AND array_length(cs.potential_conflicts, 1) IS NULL  -- No conflicts
ORDER BY cs.total_score DESC
LIMIT 5;
```

### Batch Similarity Search

```sql
-- Find similar content for multiple pages
WITH pages_to_match AS (
    SELECT id, url, title, embedding
    FROM content_embeddings
    WHERE content_type = 'drug'
    AND overall_quality_score >= 0.7
),
similarity_matrix AS (
    SELECT
        p1.url AS source_url,
        p2.url AS similar_url,
        1 - (p1.embedding <=> p2.embedding) AS similarity
    FROM pages_to_match p1
    CROSS JOIN pages_to_match p2
    WHERE p1.id != p2.id
)
SELECT
    source_url,
    array_agg(similar_url ORDER BY similarity DESC) FILTER (WHERE similarity >= 0.7) AS similar_pages
FROM similarity_matrix
GROUP BY source_url;
```

### Cluster Analysis

```sql
-- Find clusters of similar profiles using K-means-like approach
WITH random_centroids AS (
    SELECT id, profile_embedding
    FROM ai_patient_profiles
    WHERE site_id = 'site-uuid'
    ORDER BY random()
    LIMIT 5  -- 5 clusters
),
profile_clusters AS (
    SELECT
        p.id AS profile_id,
        (
            SELECT c.id
            FROM random_centroids c
            ORDER BY p.profile_embedding <=> c.profile_embedding
            LIMIT 1
        ) AS cluster_id,
        (
            SELECT 1 - (p.profile_embedding <=> c.profile_embedding)
            FROM random_centroids c
            ORDER BY p.profile_embedding <=> c.profile_embedding
            LIMIT 1
        ) AS distance_to_centroid
    FROM ai_patient_profiles p
    WHERE p.site_id = 'site-uuid'
    AND p.profile_embedding IS NOT NULL
)
SELECT
    cluster_id,
    COUNT(*) AS cluster_size,
    AVG(distance_to_centroid) AS avg_cohesion,
    array_agg(profile_id) AS members
FROM profile_clusters
GROUP BY cluster_id
ORDER BY cluster_size DESC;
```

## Performance Optimization

### Index Maintenance

```sql
-- Reindex after bulk inserts
REINDEX INDEX idx_patient_profiles_embedding;

-- Analyze table for query planner
ANALYZE ai_patient_profiles;

-- Check index usage
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan AS scans,
    idx_tup_read AS tuples_read
FROM pg_stat_user_indexes
WHERE indexname LIKE '%embedding%';
```

### Query Optimization

```sql
-- ❌ Slow: No filtering before distance calculation
SELECT * FROM ai_patient_profiles
ORDER BY profile_embedding <=> query_embedding
LIMIT 10;

-- ✅ Fast: Filter first, then distance
SELECT * FROM ai_patient_profiles
WHERE site_id = 'site-uuid'
  AND seeking_roommate = true
  AND profile_embedding IS NOT NULL
ORDER BY profile_embedding <=> query_embedding
LIMIT 10;
```

### Batch Operations

```sql
-- Batch upsert embeddings
INSERT INTO content_embeddings (id, url, title, embedding, ...)
SELECT * FROM unnest(
    ARRAY['id1', 'id2', ...]::UUID[],
    ARRAY['/url1', '/url2', ...]::TEXT[],
    ARRAY['Title 1', 'Title 2', ...]::TEXT[],
    ARRAY['[0.1, 0.2, ...]'::vector(1536), ...]::vector(1536)[]
)
ON CONFLICT (id) DO UPDATE
SET embedding = EXCLUDED.embedding, updated_at = NOW();
```

## Monitoring & Debugging

### Query Performance

```sql
-- Explain query plan
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM match_roommates(...);

-- Check slow queries
SELECT
    query,
    calls,
    mean_exec_time,
    max_exec_time
FROM pg_stat_statements
WHERE query LIKE '%match_%'
ORDER BY mean_exec_time DESC;
```

### Index Health

```sql
-- Check index bloat
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
    pg_size_pretty(pg_indexes_size(schemaname||'.'||tablename)) AS index_size
FROM pg_tables
WHERE tablename LIKE '%patient%';
```

## Security

### RLS Policies

```sql
-- Restrict access to own organization's data
ALTER TABLE ai_training_documents ENABLE ROW LEVEL SECURITY;

CREATE POLICY "org_isolation" ON ai_training_documents
FOR SELECT USING (
    organization_id IN (
        SELECT organization_id
        FROM user_organizations
        WHERE user_id = auth.uid()
    )
);

-- Restrict access to own site's profiles
ALTER TABLE ai_patient_profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "site_isolation" ON ai_patient_profiles
FOR SELECT USING (
    site_id IN (
        SELECT site_id
        FROM user_sites
        WHERE user_id = auth.uid()
    )
);
```

### Function Security

```sql
-- All functions use SECURITY DEFINER
-- Only authenticated users can execute
GRANT EXECUTE ON FUNCTION match_roommates TO authenticated;
GRANT EXECUTE ON FUNCTION match_peers TO authenticated;
GRANT EXECUTE ON FUNCTION search_training_documents TO authenticated;
```
