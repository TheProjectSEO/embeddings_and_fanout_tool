# Embeddings & Fanout Query Tool

A comprehensive toolkit for generating OpenAI embeddings and performing pgvector-based semantic search with fanout queries. This is a production-ready implementation extracted from the Sober Living SEO project.

## Overview

This toolkit provides:
- **Python Embeddings Client** - OpenAI API integration with SQLite caching
- **TypeScript/Next.js Client** - Full-stack embeddings for web applications
- **pgvector Fanout Queries** - PostgreSQL/Supabase vector similarity search
- **Content Analysis** - YMYL content quality scoring and AI-powered analysis
- **Semantic Search** - Vector-based similarity matching

## Directory Structure

```
embeddings_and_fanout_tool/
├── python/
│   ├── embeddings/          # Core Python embedding library
│   │   ├── client.py        # OpenAI client with caching
│   │   ├── cache.py         # SQLite embedding cache
│   │   ├── models.py        # Data models
│   │   └── analysis/        # Content analysis modules
│   │       ├── answer_density.py
│   │       ├── citations.py
│   │       ├── clustering.py
│   │       ├── completeness.py
│   │       ├── entities.py
│   │       └── rag.py
│   └── scripts/
│       ├── generate_embeddings.py    # Batch embedding generation
│       └── run_embedding_analysis.py # Full content analysis
│
├── typescript/
│   ├── lib/
│   │   ├── embeddings/      # Next.js embedding client
│   │   │   └── client.ts    # OpenAI + GPT-4o-mini analysis
│   │   └── ai/              # AI-powered features
│   │       ├── matching.ts  # Roommate/peer matching
│   │       └── training.ts  # Training document search
│   └── api/
│       ├── search/
│       │   └── semantic/    # Semantic search endpoint
│       │       └── route.ts
│       └── content/
│           ├── analyze_route.ts  # Content analysis API
│           └── quality_route.ts  # Quality scoring API
│
├── sql/
│   └── pgvector_fanout_queries.sql  # All vector similarity RPC functions
│
└── docs/
    ├── ARCHITECTURE.md      # System architecture
    ├── PYTHON_USAGE.md      # Python client guide
    ├── TYPESCRIPT_USAGE.md  # TypeScript client guide
    └── SQL_FUNCTIONS.md     # pgvector function reference
```

## Features

### Python Embedding Client

**Caching**: Automatic SQLite-based caching to avoid re-embedding unchanged content
- Saves ~$0.00002/1K tokens
- Content hashing for cache invalidation
- Batch processing support

**Rate Limiting**: Built-in delays between API calls
- Default 0.1s between batches
- Configurable batch size (default 100)

**Usage Tracking**:
- API call count
- Cache hit ratio
- Token usage and cost estimation

### TypeScript Embedding Client

**Dual Analysis**:
- OpenAI `text-embedding-3-small` for embeddings (1536 dimensions)
- GPT-4o-mini for detailed content analysis

**YMYL Content Scoring**:
- Completeness score (missing sections detection)
- Entity coverage (SAMHSA, NIDA, treatment modalities, etc.)
- Citation potential (statistics, research claims)
- E-E-A-T signals (experience, expertise, authority, trust)
- Answer density (how well content answers questions)

**Content Quality Dashboard**:
- Publish-ready detection
- Quality issues identification
- Actionable recommendations

### pgvector Fanout Queries

**Vector Similarity Search** using PostgreSQL pgvector extension:
- Cosine distance operator (`<=>`)
- IVFFlat indexes for fast approximate nearest neighbor search
- Optimized for 1536-dimensional embeddings

**RPC Functions**:

1. **`match_roommates()`** - Find compatible roommates
   - Filters by site, seeking_roommate status
   - Returns similarity score + profile metadata
   - Excludes self from results

2. **`match_peers()`** - Find peer support matches
   - Filters by site, seeking_peer_support status
   - Prioritizes shared recovery experiences
   - Returns personality traits, interests, sobriety data

3. **`search_training_documents()`** - Semantic document search
   - Filters by organization, category, active status
   - Similarity threshold (default 0.5)
   - Returns document content + metadata

4. **`calculate_compatibility_score()`** - Rule-based + vector scoring
   - Combines embedding similarity (40 points)
   - Lifestyle compatibility (30 points)
   - Recovery stage matching (20 points)
   - Interest overlap (10 points)
   - Returns conflict warnings

5. **`match_content()`** - General content similarity search
   - Used for semantic search across all content
   - Filters by content type
   - Configurable match threshold and limit

## Quick Start

### Python

```python
from embeddings.client import EmbeddingClient

# Initialize with caching
client = EmbeddingClient(use_cache=True)

# Single embedding
result = client.get_embedding("Your text here")
print(f"Embedding: {result.embedding[:5]}...")  # First 5 dims
print(f"Tokens used: {result.token_count}")

# Batch embeddings
texts = ["Text 1", "Text 2", "Text 3"]
results = client.get_embeddings_batch(texts)

# Usage stats
stats = client.get_usage_stats()
print(f"API calls: {stats['api_calls']}")
print(f"Cache hits: {stats['cache_hits']}")
print(f"Estimated cost: {stats['estimated_cost']}")
```

### TypeScript/Next.js

```typescript
import { getEmbedding, analyzePageContent, cosineSimilarity } from '@/lib/embeddings/client'

// Get embedding
const { embedding, tokensUsed } = await getEmbedding("Your text")

// Full page analysis (GPT-4o-mini + embeddings)
const analysis = await analyzePageContent(
  content,
  title,
  url,
  pageType,
  targetKeyword
)

console.log(`Overall quality: ${analysis.overallQualityScore}`)
console.log(`Publish ready: ${analysis.publishReady}`)
console.log(`Issues: ${analysis.qualityIssues}`)

// Compute similarity
const similarity = cosineSimilarity(embedding1, embedding2)
```

### SQL/Supabase

```sql
-- Apply migration
\i sql/pgvector_fanout_queries.sql

-- Find roommate matches
SELECT * FROM match_roommates(
  query_embedding := '[0.1, 0.2, ...]'::vector(1536),
  p_site_id := 'abc123',
  exclude_profile_id := 'xyz789',
  match_limit := 10
);

-- Semantic search training docs
SELECT * FROM search_training_documents(
  query_embedding := '[0.1, 0.2, ...]'::vector(1536),
  p_organization_id := 'org123',
  p_category := 'policies',
  match_limit := 5,
  similarity_threshold := 0.7
);

-- Calculate compatibility
SELECT * FROM calculate_compatibility_score(
  profile_a_id := 'profile1',
  profile_b_id := 'profile2'
);
```

## Architecture

### Embedding Pipeline

```
Content Input
    ↓
Python/TS Client
    ↓
Check SQLite Cache → Cache Hit? → Return Cached
    ↓ (Cache Miss)
OpenAI API (text-embedding-3-large/small)
    ↓
Store in Cache
    ↓
Return Embedding (1536 or 3072 dims)
    ↓
Store in Supabase (pgvector)
```

### Fanout Query Pipeline

```
User Query
    ↓
Generate Embedding
    ↓
Supabase RPC Call
    ↓
pgvector Cosine Distance (<=>)
    ↓
IVFFlat Index Scan
    ↓
Filter + Order Results
    ↓
Return Top K Matches
```

### Content Analysis Pipeline

```
Raw HTML/Markdown
    ↓
Extract Text
    ↓
Generate Embedding + GPT-4o-mini Analysis (parallel)
    ↓
Pattern Matching (local):
  - Entity Coverage
  - Citation Opportunities
  - Answer Density
    ↓
Merge GPT + Local Scores
    ↓
Publish Ready Decision
```

## Environment Variables

### Python

```bash
OPENAI_API_KEY=sk-...
```

### TypeScript/Next.js

```bash
OPENAI_API_KEY=sk-...
NEXT_PUBLIC_SUPABASE_URL=https://...
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
```

## Cost Estimates

### text-embedding-3-large (3072 dims)
- $0.00013 per 1K tokens
- Average page (2000 words) ≈ 2500 tokens = $0.000325
- With caching: 50-80% cost reduction

### text-embedding-3-small (1536 dims)
- $0.00002 per 1K tokens
- Average page (2000 words) ≈ 2500 tokens = $0.00005
- 6.5x cheaper than large model

### GPT-4o-mini (content analysis)
- $0.00015 per 1K input tokens
- $0.0006 per 1K output tokens
- Average analysis: ~$0.002 per page

## Performance

### Python Client
- Batch processing: ~100 texts/batch
- Rate limit: 0.1s delay between batches
- Cache hit: <1ms
- API call: ~200-500ms

### PostgreSQL pgvector
- IVFFlat index: O(log n) approximate search
- 1M embeddings: <50ms query time
- Lists parameter: 100 (tunable)

## Use Cases

1. **Content Quality Dashboard** - Analyze all pages for SEO readiness
2. **Semantic Search** - Find related content across your site
3. **Keyword Clustering** - Group keywords by semantic similarity
4. **Patient Matching** - Roommate/peer support recommendations (healthcare)
5. **Document Q&A** - RAG-based training assistant
6. **Citation Detection** - Identify content worthy of being cited by AI
7. **Gap Analysis** - Find missing topics in your content

## Database Schema

### content_embeddings table

```sql
CREATE TABLE content_embeddings (
  id UUID PRIMARY KEY,
  page_id UUID REFERENCES pages(id),
  content_hash TEXT UNIQUE,
  content_type TEXT,
  url TEXT,
  title TEXT,
  embedding vector(1536),  -- or 3072
  completeness_score FLOAT,
  answer_density_score FLOAT,
  citation_potential_score FLOAT,
  rag_retrieval_score FLOAT,
  overall_quality_score FLOAT,
  entity_coverage JSONB,
  citation_opportunities JSONB,
  primary_keyword TEXT,
  publish_ready BOOLEAN,
  quality_issues TEXT[],
  analyzed_at TIMESTAMPTZ
);

CREATE INDEX idx_content_embeddings_vector
ON content_embeddings
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

## Dependencies

### Python
```
openai>=1.0.0
numpy>=1.24.0
```

### TypeScript/Next.js
```
openai
next
@supabase/supabase-js
```

### PostgreSQL/Supabase
```
pgvector extension
PostgreSQL 14+
```

## License

Extracted from the Sober Living SEO project. Use freely for your own projects.

## Credits

Built for addiction treatment and sober living marketing with YMYL (Your Money Your Life) compliance in mind.
