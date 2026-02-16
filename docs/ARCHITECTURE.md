# Architecture Documentation

## System Overview

This embeddings and fanout query system is designed for production-grade semantic search and content analysis at scale. It combines OpenAI embeddings, SQLite caching, and PostgreSQL pgvector for a complete vector search pipeline.

## Components

### 1. Embedding Generation Layer

#### Python Client (`python/embeddings/client.py`)

**Purpose**: Generate embeddings with automatic caching and rate limiting

**Key Features**:
- OpenAI API integration (text-embedding-3-large, 3072 dimensions)
- SQLite cache for cost savings
- Batch processing (up to 100 texts per API call)
- Rate limiting (0.1s between batches)
- Usage tracking and cost estimation

**Flow**:
```
Input Text
    ↓
Compute SHA-256 Hash
    ↓
Check SQLite Cache
    ↓
Cache Hit? → Return Cached Embedding
    ↓ (Cache Miss)
Call OpenAI API
    ↓
Store in Cache
    ↓
Return Embedding + Metadata
```

**Performance**:
- Cache hit: <1ms
- API call: 200-500ms
- Batch of 100: ~5-10 seconds (with rate limiting)

#### TypeScript Client (`typescript/lib/embeddings/client.ts`)

**Purpose**: Next.js/React embedding generation with GPT-4o-mini content analysis

**Key Features**:
- OpenAI `text-embedding-3-small` (1536 dimensions) - 6.5x cheaper
- GPT-4o-mini for detailed content analysis
- YMYL content scoring (E-E-A-T, completeness, entity coverage)
- Publish-ready detection
- Citation opportunity identification

**Dual Analysis Approach**:
1. **Embedding Generation**: Fast, cheap vector representation
2. **GPT Analysis**: Detailed, contextual quality assessment

**Flow**:
```
Content + Metadata
    ↓
[Parallel Execution]
    ├─→ getEmbedding() → OpenAI Embeddings API
    └─→ analyzeContentWithGPT() → GPT-4o-mini
    ↓
Merge Results
    ↓
Local Pattern Matching (entity coverage, citations)
    ↓
Calculate Composite Scores
    ↓
Return FullPageAnalysis
```

**GPT-4o-mini JSON Mode**:
- Structured output (type: 'json_object')
- Temperature: 0.1 (deterministic)
- Max tokens: 4000
- Prompt: 1200 tokens (system instructions + taxonomy)

---

### 2. Caching Layer

#### SQLite Cache (`python/embeddings/cache.py`)

**Purpose**: Avoid redundant API calls and save costs

**Schema**:
```sql
CREATE TABLE embeddings (
    content_hash TEXT PRIMARY KEY,  -- SHA-256 of input text
    text TEXT NOT NULL,
    embedding TEXT NOT NULL,        -- JSON-serialized vector
    model TEXT NOT NULL,
    dimensions INTEGER NOT NULL,
    token_count INTEGER,
    created_at TEXT NOT NULL,
    accessed_at TEXT NOT NULL,
    access_count INTEGER DEFAULT 1
);

CREATE INDEX idx_model ON embeddings(model);
CREATE INDEX idx_created_at ON embeddings(created_at);
```

**Operations**:
- `get(text, model)` - Retrieve cached embedding
- `set(result)` - Store new embedding
- `get_stats()` - Cache hit ratio, savings estimate
- `prune_old(days)` - Remove stale embeddings

**Cache Invalidation**:
- Content-based (SHA-256 hash)
- If text changes by 1 character, new embedding is generated
- Old cache entry is replaced

**Cost Savings**:
- 50-80% reduction in API costs (typical content sites)
- Cache hit saves $0.000325 per page (text-embedding-3-large)
- For 1000 pages analyzed 5 times: $1.625 → $0.325 saved = 80% reduction

---

### 3. Vector Storage & Search

#### PostgreSQL pgvector (`sql/pgvector_fanout_queries.sql`)

**Purpose**: Fast similarity search over large embedding collections

**Extension**:
```sql
CREATE EXTENSION vector;
```

**Vector Type**:
```sql
vector(1536)  -- for text-embedding-3-small
vector(3072)  -- for text-embedding-3-large
```

**Index Strategy**:
```sql
CREATE INDEX idx_patient_profiles_embedding
ON ai_patient_profiles
USING ivfflat (profile_embedding vector_cosine_ops)
WITH (lists = 100);
```

**IVFFlat Index**:
- Inverted file with flat compression
- Approximate nearest neighbor (ANN) search
- Trade-off: Speed vs. Accuracy
- `lists` parameter: Number of clusters (100 = balanced)
- Best for: 10K - 1M embeddings

**Distance Operator**:
```sql
<=> -- Cosine distance (1 - cosine similarity)
```

**Similarity Score Conversion**:
```sql
similarity_score = 1 - (embedding1 <=> embedding2)
```

**Query Pattern** (Fanout):
```sql
SELECT *
FROM ai_patient_profiles
WHERE site_id = $1
  AND seeking_roommate = true
  AND profile_embedding IS NOT NULL
ORDER BY profile_embedding <=> $query_embedding
LIMIT 10;
```

**Performance**:
- 1K embeddings: <5ms
- 10K embeddings: ~10-20ms
- 100K embeddings: ~30-50ms
- 1M embeddings: ~50-100ms (with proper indexing)

---

### 4. RPC Functions (Fanout Queries)

#### Roommate Matching

**Function**: `match_roommates(query_embedding, site_id, exclude_profile_id, match_limit)`

**Algorithm**:
1. Filter by site_id
2. Filter by seeking_roommate = true
3. Filter by profile_embedding IS NOT NULL
4. Exclude self
5. Compute cosine distance
6. Order by distance (ascending)
7. Limit results
8. Convert distance to similarity score (1 - distance)

**Use Case**: Find compatible roommates for sober living patients

**Filters**:
- Same site/facility
- Seeking roommate status
- Valid embedding exists

**Returns**:
- profile_id, lead_id
- Demographics (age, gender)
- Substances (primary_substance)
- Recovery (recovery_stage, days_sober)
- Preferences (sleep_schedule, noise_tolerance, cleanliness_level)
- Interests/hobbies
- Similarity score (0-1)

#### Peer Support Matching

**Function**: `match_peers(query_embedding, site_id, exclude_profile_id, match_limit)`

**Difference from Roommate Matching**:
- Filters by seeking_peer_support = true
- Returns personality_traits, meeting_preference
- Includes sobriety_date, substances_used array

**Use Case**: Match patients with similar recovery journeys for peer support groups

#### Training Document Search

**Function**: `search_training_documents(query_embedding, org_id, category, limit, threshold)`

**Algorithm**:
1. Filter by organization_id
2. Filter by is_active = true
3. Optional: Filter by category
4. Compute similarity
5. Filter by similarity >= threshold (default 0.5)
6. Order by similarity (descending)
7. Limit results

**Use Case**: RAG-based Q&A for staff training (SOPs, policies, procedures)

**Returns**:
- document_id, title, category
- tags, content
- file_url, file_type, version
- updated_at
- similarity_score

**Threshold Logic**:
- 0.9+ : Exact/near-exact match
- 0.7-0.9 : Highly relevant
- 0.5-0.7 : Moderately relevant
- <0.5 : Low relevance (filtered out)

#### Compatibility Scoring

**Function**: `calculate_compatibility_score(profile_a_id, profile_b_id)`

**Hybrid Approach** (Vector + Rules):

1. **Embedding Similarity** (40 points):
   - Cosine similarity of profile embeddings
   - Captures overall personality/preferences match

2. **Lifestyle Compatibility** (30 points):
   - Sleep schedule match: 10 points
   - Noise tolerance match: 10 points
   - Cleanliness level match: 10 points
   - Partial match (one "flexible"): 5 points

3. **Recovery Compatibility** (20 points):
   - Same recovery stage: 10 points
   - Similar sobriety time (±90 days): 10 points
   - Partial match (±180 days): 5 points

4. **Interest Overlap** (10 points):
   - Count shared interests/hobbies
   - 2 points per shared interest (max 10)

**Conflict Detection**:
- Different sleep schedules
- Different noise tolerance
- Different cleanliness expectations

**Returns**:
- total_score (0-100)
- embedding_similarity
- lifestyle_score
- recovery_score
- interest_overlap (count)
- potential_conflicts (array)

---

### 5. Content Analysis Pipeline

#### YMYL Content Scoring

**Metrics**:

1. **Completeness Score** (0-1):
   - Has intro/definition?
   - Has benefits section?
   - Has process/how-to?
   - Has FAQ?
   - Has CTA?
   - Has statistics?
   - Has expert citations?
   - Sufficient length (>1500 words)?

2. **Entity Coverage** (0-1):
   - Organizations: SAMHSA, NIDA, AA, NA, etc.
   - Treatment Modalities: CBT, DBT, MAT, etc.
   - Medications: Suboxone, Vivitrol, methadone, etc.
   - Conditions: AUD, OUD, SUD, dual diagnosis, etc.
   - Levels of Care: detox, inpatient, PHP, IOP, etc.
   - Concepts: evidence-based, harm reduction, etc.

3. **Answer Density** (0-1):
   - Question indicators: "what is", "how to", "why", etc.
   - Answer indicators: "is a", "means", "typically", etc.
   - Ratio of answerable to total indicators

4. **Citation Potential** (0-1):
   - Statistics with percentages
   - Research-backed claims
   - Comparison content
   - Definitional content
   - Step-by-step instructions

5. **RAG Retrieval Score** (0-1):
   - (Completeness + Answer Density) / 2
   - Measures how well LLMs can extract answers

6. **E-E-A-T Signals** (GPT-analyzed):
   - Experience: Personal stories, case studies
   - Expertise: Medical/clinical knowledge
   - Authoritativeness: Citations, credentials
   - Trustworthiness: Transparency, accuracy

**Overall Quality Score**:
```
= completeness * 0.3
+ answer_density * 0.2
+ entity_coverage * 0.25
+ citation_potential * 0.15
+ rag_retrieval * 0.1
```

**Publish-Ready Criteria**:
- Overall quality >= 0.6 (60%)
- Quality issues <= 2

---

## Data Flow Diagrams

### Content Ingestion Flow

```
CSV/Database
    ↓
Load Content (URL, Title, Body, Metadata)
    ↓
Batch into Groups of 100
    ↓
For Each Batch:
    ├─→ Check Cache (SQLite)
    ├─→ Generate Embeddings (OpenAI API)
    └─→ Store in Cache
    ↓
Save to JSON/Supabase
    ↓
Create pgvector Indexes
```

### Semantic Search Flow

```
User Query (Text)
    ↓
Generate Query Embedding
    ↓
Supabase RPC Call: match_content()
    ↓
pgvector Fanout Query:
    - Filter by content_type (optional)
    - Compute cosine distance
    - Order by distance
    - Limit to top K
    ↓
Return Results (URL, Title, Similarity)
```

### Content Analysis Flow

```
Page Content (HTML/Markdown)
    ↓
Extract Text (strip tags, clean)
    ↓
Parallel Execution:
    ├─→ Generate Embedding (OpenAI)
    └─→ GPT-4o-mini Analysis (completeness, entities, E-E-A-T)
    ↓
Local Pattern Matching:
    ├─→ Entity Coverage (taxonomy-based)
    ├─→ Citation Opportunities (regex patterns)
    └─→ Answer Density (indicator counting)
    ↓
Merge Scores
    ↓
Store in Supabase (content_embeddings table)
    ↓
Return Analysis + Recommendations
```

---

## Scaling Considerations

### Embedding Generation

**Bottlenecks**:
- OpenAI API rate limits (3500 RPM for Tier 2)
- SQLite write contention (high concurrency)

**Solutions**:
- Batch processing (100 texts per call)
- Rate limiting (0.1s delays)
- Upgrade to Redis for cache (high concurrency)
- Use multiple API keys (parallel processing)

### Vector Search

**Bottlenecks**:
- Index scan time (grows with dataset size)
- Memory usage (embeddings stored in RAM for IVFFlat)

**Solutions**:
- Use HNSW index for >1M embeddings (better accuracy, memory trade-off)
- Shard by site_id or organization_id (partition table)
- Use approximate search (IVFFlat) for speed vs exact search

**HNSW vs IVFFlat**:

| Feature | IVFFlat | HNSW |
|---------|---------|------|
| Speed | Fast | Faster |
| Accuracy | Good | Better |
| Memory | Low | High |
| Best for | 10K-1M | 100K-10M+ |
| Index build | Fast | Slow |

### Content Analysis

**Bottlenecks**:
- GPT-4o-mini API latency (500-2000ms per page)
- Cost at scale (1000 pages = $2-4)

**Solutions**:
- Cache analysis results (content_hash-based)
- Run analysis async (background jobs)
- Use smaller model for pre-filtering (embeddings-only)
- Batch analyze only changed pages

---

## Security Considerations

### RPC Functions

**SECURITY DEFINER**:
- Functions run with owner's permissions (not caller's)
- Required for accessing protected tables

**search_path = public**:
- Prevents schema injection attacks
- Forces explicit table references

**GRANT EXECUTE TO authenticated**:
- Only authenticated users can call functions
- Prevents anonymous access

### Row-Level Security (RLS)

**Recommended Policies**:

```sql
-- Users can only see their own organization's data
CREATE POLICY "org_isolation" ON ai_training_documents
FOR SELECT USING (organization_id IN (
  SELECT organization_id FROM user_organizations
  WHERE user_id = auth.uid()
));

-- Users can only see their own site's profiles
CREATE POLICY "site_isolation" ON ai_patient_profiles
FOR SELECT USING (site_id IN (
  SELECT site_id FROM user_sites
  WHERE user_id = auth.uid()
));
```

### API Key Protection

**Never expose in client code**:
```typescript
// ❌ WRONG
const openai = new OpenAI({
  apiKey: process.env.NEXT_PUBLIC_OPENAI_API_KEY  // Exposed to browser!
})

// ✅ CORRECT
const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY  // Server-side only
})
```

**Use API routes**:
- All OpenAI calls must go through Next.js API routes
- API routes run server-side (Node.js runtime)
- Client calls API routes via fetch()

---

## Monitoring & Observability

### Key Metrics

1. **Embedding Generation**:
   - API calls per hour
   - Cache hit ratio
   - Average latency
   - Token usage
   - Cost per 1K embeddings

2. **Vector Search**:
   - Query latency (p50, p95, p99)
   - Index scan time
   - Result count distribution
   - Similarity score distribution

3. **Content Analysis**:
   - Analysis duration
   - Publish-ready ratio
   - Quality score distribution
   - Top quality issues (frequency)

### Logging

**Python Client**:
```python
stats = client.get_usage_stats()
print(f"API calls: {stats['api_calls']}")
print(f"Cache hits: {stats['cache_hits']}")
print(f"Tokens: {stats['tokens_used']}")
print(f"Cost: {stats['estimated_cost']}")
```

**Supabase Logs**:
- Enable function logs in dashboard
- Track RPC call duration
- Monitor slow queries (>100ms)

**Recommended Tools**:
- Supabase Logs (built-in)
- Sentry (error tracking)
- LogRocket (session replay for client issues)
- DataDog (APM for API routes)

---

## Cost Optimization

### Embedding Costs

**Model Selection**:
- `text-embedding-3-small`: $0.02/1M tokens (1536 dims)
- `text-embedding-3-large`: $0.13/1M tokens (3072 dims)
- **6.5x price difference**

**When to use small**:
- Semantic search (general queries)
- Content similarity
- Most use cases (>90%)

**When to use large**:
- Fine-grained distinctions required
- Scientific/medical content
- Multi-language content

**Caching Impact**:
- First run: 100% API calls
- Incremental updates: 10-20% API calls
- Re-analysis: 80-90% cache hits

**Example** (1000 pages, 2000 words each):
```
Without cache:
  - text-embedding-3-small: $0.05
  - text-embedding-3-large: $0.325

With cache (80% hit rate):
  - text-embedding-3-small: $0.01
  - text-embedding-3-large: $0.065
```

### pgvector Costs

**Storage**:
- 1536-dim embedding: ~6KB per row
- 1M embeddings: ~6GB storage
- Supabase: $0.125/GB/month = $0.75/month

**Compute**:
- IVFFlat index scan: Minimal CPU
- HNSW index scan: Moderate CPU

**Free Tier** (Supabase):
- 500MB storage (83K embeddings)
- Unlimited queries

---

## Best Practices

### Embedding Generation

1. **Always use caching** - 50-80% cost savings
2. **Batch process** - Up to 100 texts per API call
3. **Rate limit** - Avoid hitting API limits
4. **Monitor token usage** - Set budget alerts
5. **Hash content** - SHA-256 for cache invalidation

### Vector Search

1. **Index your embeddings** - IVFFlat or HNSW
2. **Filter before distance** - Use WHERE clauses to reduce search space
3. **Set reasonable limits** - Don't return 1000+ results
4. **Use thresholds** - Filter by minimum similarity (e.g., 0.5)
5. **Monitor query time** - Optimize indexes if >100ms

### Content Analysis

1. **Cache GPT results** - Expensive, should be cached by content_hash
2. **Run async** - Don't block user workflows
3. **Batch analyze** - Only changed/new pages
4. **Set quality thresholds** - Define "publish-ready" for your domain
5. **Track trends** - Monitor average quality over time

### Security

1. **Use RLS policies** - Isolate data by org/site
2. **SECURITY DEFINER** - For RPC functions accessing protected tables
3. **Never expose API keys** - Server-side only
4. **Validate inputs** - Sanitize before embedding
5. **Audit function calls** - Log who called what
