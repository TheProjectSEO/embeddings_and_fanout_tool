# Changelog

## v1.0.0 - Initial Release (2026-02-10)

### Extracted Components

**Python Embeddings Library**:
- ✅ OpenAI client with SQLite caching (`python/embeddings/client.py`)
- ✅ Embedding cache with SHA-256 hashing (`python/embeddings/cache.py`)
- ✅ Data models for embeddings and analysis (`python/embeddings/models.py`)
- ✅ Content analysis modules:
  - Answer density analysis
  - Citation opportunity detection
  - Keyword clustering
  - Completeness scoring
  - Entity coverage analysis
  - RAG chunk optimization
- ✅ Batch embedding generation script (`python/scripts/generate_embeddings.py`)
- ✅ Full analysis pipeline (`python/scripts/run_embedding_analysis.py`)

**TypeScript/Next.js Library**:
- ✅ Embeddings client with GPT-4o-mini analysis (`typescript/lib/embeddings/client.ts`)
- ✅ AI matching service for roommates/peers (`typescript/lib/ai/matching.ts`)
- ✅ Training document search (`typescript/lib/ai/training.ts`)
- ✅ Semantic search API route (`typescript/api/search/semantic/route.ts`)
- ✅ Content analysis API route (`typescript/api/content/analyze_route.ts`)
- ✅ Quality scoring API route (`typescript/api/content/quality_route.ts`)

**PostgreSQL/Supabase**:
- ✅ pgvector extension setup
- ✅ IVFFlat index creation
- ✅ RPC functions for fanout queries:
  - `match_roommates()` - Roommate matching
  - `match_peers()` - Peer support matching
  - `search_training_documents()` - Semantic document search
  - `calculate_compatibility_score()` - Hybrid scoring
  - `match_content()` - General content search
  - `get_matching_stats()` - Admin statistics
  - `get_training_stats()` - Usage analytics
  - `get_patient_profile_by_lead()` - Helper function

**Documentation**:
- ✅ README.md - Complete overview and quick start
- ✅ ARCHITECTURE.md - System design and data flow
- ✅ PYTHON_USAGE.md - Python client guide with examples
- ✅ SQL_FUNCTIONS.md - Complete SQL reference
- ✅ INSTALL.md - Installation instructions
- ✅ CHANGELOG.md - Version history

**Project Files**:
- ✅ package.json - Node.js dependencies
- ✅ requirements.txt - Python dependencies
- ✅ .gitignore - Git exclusions

### Features

**Embedding Generation**:
- OpenAI text-embedding-3-large (3072 dims) and text-embedding-3-small (1536 dims)
- Automatic SQLite caching (50-80% cost savings)
- Batch processing (100 texts per API call)
- Rate limiting and usage tracking

**Content Analysis**:
- YMYL content scoring (completeness, E-E-A-T)
- Entity coverage (SAMHSA, NIDA, treatment modalities, etc.)
- Citation potential detection
- Answer density measurement
- Publish-ready determination
- GPT-4o-mini detailed analysis

**Vector Search**:
- pgvector cosine distance search
- IVFFlat approximate nearest neighbor
- Multi-stage filtering (site, organization, status)
- Configurable similarity thresholds
- Top-K result limiting

**Hybrid Scoring**:
- Vector similarity (40 points)
- Lifestyle compatibility (30 points)
- Recovery stage matching (20 points)
- Interest overlap (10 points)
- Conflict detection

### Performance

**Python Client**:
- Cache hit: <1ms
- API call: 200-500ms
- Batch of 100: ~5-10 seconds

**pgvector Queries**:
- 1K embeddings: <5ms
- 10K embeddings: ~10-20ms
- 100K embeddings: ~30-50ms
- 1M embeddings: ~50-100ms (with IVFFlat)

**GPT-4o-mini Analysis**:
- Average latency: 500-2000ms per page
- Cost: ~$0.002 per page

### Cost Estimates

**Embeddings**:
- text-embedding-3-small: $0.02/1M tokens
- text-embedding-3-large: $0.13/1M tokens
- Average page (2000 words): $0.00005 - $0.000325

**GPT Analysis**:
- Input: $0.00015/1K tokens
- Output: $0.0006/1K tokens
- Average: $0.002 per page

**Storage (Supabase)**:
- 1M embeddings (1536-dim): ~6GB
- Cost: $0.75/month

### Known Limitations

1. **SQLite Cache**: Not suitable for high concurrency (use Redis instead)
2. **IVFFlat Index**: Approximate search (99% accuracy typical)
3. **Token Limits**: Max 8191 tokens per embedding (truncate longer texts)
4. **GPT Rate Limits**: 3500 RPM for Tier 2 accounts

### Source

Extracted from **Sober Living SEO Project** (February 2026)
- Production-tested on addiction treatment/sober living websites
- YMYL (Your Money Your Life) content compliance
- Multi-tenant SaaS architecture
- Used for semantic search, content quality dashboards, and patient matching

### License

MIT License - Use freely in your own projects

### Credits

Built for healthcare marketing with deep expertise in:
- OpenAI embeddings and GPT-4o-mini
- PostgreSQL pgvector optimization
- YMYL content quality assessment
- Addiction treatment industry requirements
