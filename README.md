# Embeddings & Fanout Tool

A **domain-agnostic** toolkit for semantic content analysis, AI optimization, and vector-based matching. Works across any industry including healthcare, e-commerce, real estate, education, and more.

## What is This?

This toolkit combines **OpenAI embeddings** with **PostgreSQL pgvector** to provide:

1. **Content Analysis** - Semantic evaluation of entity coverage, topic completeness, answer density, and citation opportunities
2. **Profile Matching** - Vector similarity-based matching for any domain (roommates, products, properties, courses, etc.)
3. **Domain Flexibility** - YAML-based configuration system supporting unlimited industries without code changes

## Key Features

✅ **Domain-Agnostic Architecture** - Single codebase supports healthcare, e-commerce, real estate, education, and custom domains
✅ **YAML Configuration** - Define entities, topics, questions, and matching logic without touching source code
✅ **Production-Ready Python** - Embedding generation, caching, and comprehensive content analysis
✅ **TypeScript/Next.js Ready** - Client-side config loading and generic profile matching
✅ **Supabase/PostgreSQL Integration** - Generic SQL functions with backward-compatible wrappers
✅ **Backward Compatible** - Existing addiction treatment implementations work without changes

## Quick Start

### 1. Install Dependencies

```bash
# Python
pip install -r requirements.txt

# TypeScript (if using Next.js client)
npm install js-yaml
```

### 2. Set Your OpenAI API Key

```bash
export OPENAI_API_KEY="sk-..."
```

### 3. Choose or Create a Domain Config

Use one of the included configs:

```bash
# Addiction treatment (default)
configs/domains/addiction_treatment.yaml

# E-commerce
configs/domains/ecommerce.yaml

# Real estate
configs/domains/real_estate.yaml

# Education
configs/domains/education.yaml
```

Or create your own following the schema at `configs/schemas/domain_config.schema.json`.

### 4. Run Content Analysis

```bash
# Using default domain (addiction_treatment)
python python/scripts/run_embedding_analysis.py --embeddings path/to/embeddings.json

# Using custom domain
python python/scripts/run_embedding_analysis.py \
  --embeddings path/to/embeddings.json \
  --config configs/domains/ecommerce.yaml
```

### 5. Use in Your Application

#### Python

```python
from embeddings.config import DomainConfig
from embeddings.analyzer import ContentAnalyzer

# Load domain config
config = DomainConfig.load('configs/domains/ecommerce.yaml')

# Initialize analyzer
analyzer = ContentAnalyzer(config)
analyzer.initialize()

# Analyze content
results = analyzer.analyze_all(content_embedding, content_text)

print(f"Entity Coverage: {results['entity_coverage'].overall_coverage}")
print(f"Completeness: {results['completeness'].completeness_score}")
```

#### TypeScript

```typescript
import { DomainConfigLoader } from '@/lib/config/domain-config'
import { GenericProfileMatcher } from '@/lib/ai/generic-matcher'

// Load config
const config = DomainConfigLoader.load('configs/domains/real_estate.yaml')

// Create matcher
const matcher = new GenericProfileMatcher(config)

// Calculate compatibility
const result = matcher.calculateCompatibility(profile1, profile2)
console.log(`Match Score: ${result.score}%`)
```

#### SQL

```sql
-- Generic profile matching (any domain)
SELECT * FROM match_profiles(
  query_embedding := embedding_vector,
  p_filter_value := 'org-123',
  p_filter_field := 'organization_id',
  p_match_status_field := 'is_active',
  match_limit := 10
);

-- Returns JSONB profile data for flexible client-side processing
```

## Use Cases by Industry

### Healthcare & Addiction Treatment

- **Entity Coverage**: Track mentions of SAMHSA, NIDA, treatment modalities, medications
- **Profile Matching**: Roommate and peer support matching based on recovery stage, sobriety time
- **Content Quality**: Ensure YMYL content meets E-E-A-T standards

### E-Commerce

- **Entity Coverage**: Monitor brand mentions, product categories, certifications
- **Profile Matching**: Product recommendations based on customer preferences
- **Content Quality**: Complete product specs, pricing, reviews, and shipping info

### Real Estate

- **Entity Coverage**: Property types, amenities, location features
- **Profile Matching**: Buyer-property matching based on bedrooms, budget, school district
- **Content Quality**: Complete listings with square footage, taxes, and neighborhood details

### Education

- **Entity Coverage**: Institutions, subjects, credentials, teaching methods
- **Profile Matching**: Student-course matching based on skill level, budget, time commitment
- **Content Quality**: Program details, outcomes, instructor credentials

## Configuration Guide

See [docs/CONFIG_GUIDE.md](docs/CONFIG_GUIDE.md) for complete configuration reference including:

- YAML schema documentation
- Field-by-field explanations
- Matching logic types (exact_bonus, proximity, overlap_count, etc.)
- Citation pattern configuration
- Quality threshold tuning
- 10+ domain-specific examples

## Migration from Hardcoded Version

If you're upgrading from the hardcoded addiction treatment version:

✅ **Zero Breaking Changes** - Default config is `addiction_treatment.yaml`
✅ **All Functions Work** - Existing `match_roommates()` and `match_peers()` SQL functions unchanged
✅ **No Code Changes Required** - Python and TypeScript continue working as-is

See [docs/MIGRATION.md](docs/MIGRATION.md) for detailed migration steps and FAQ.

## Architecture

```
configs/
├── schemas/
│   └── domain_config.schema.json      # JSON schema for validation
├── domains/
│   ├── addiction_treatment.yaml       # Healthcare example
│   ├── ecommerce.yaml                 # E-commerce example
│   ├── real_estate.yaml               # Real estate example
│   └── education.yaml                 # Education example
└── default_domain.txt                 # Points to default config

python/
├── embeddings/
│   ├── config.py                      # YAML config loader
│   ├── analyzer.py                    # Content analyzer factory
│   ├── client.py                      # OpenAI embedding client
│   └── analysis/
│       ├── entities.py                # Entity coverage analysis
│       ├── completeness.py            # Topic completeness
│       ├── answer_density.py          # Question answering
│       └── citations.py               # Citation optimization

typescript/
├── lib/
│   ├── config/
│   │   └── domain-config.ts           # TypeScript config loader
│   ├── embeddings/
│   │   └── client.ts                  # Embedding client
│   └── ai/
│       └── generic-matcher.ts         # Generic profile matcher

sql/
└── pgvector_fanout_queries.sql        # Generic + legacy SQL functions
```

## Examples

### Creating a Custom Domain Config

```yaml
domain:
  name: "travel"
  display_name: "Travel & Hospitality"
  version: "1.0.0"

entities:
  destinations:
    - "Paris France"
    - "Tokyo Japan"
    - "New York City USA"

  accommodations:
    - "hotels luxury"
    - "vacation rentals Airbnb"
    - "hostels budget"

topics:
  trip_planning:
    - "flight booking"
    - "hotel reservations"
    - "itinerary planning"

questions:
  - "What is the best time to visit Paris?"
  - "How much does a trip to Tokyo cost?"
  - "What are the top attractions in New York?"

matching:
  profile_fields:
    traveler_preferences:
      - name: "budget_range"
        type: "enum"
        weight: 30
        matching_type: "adjacent_bonus"
        values: ["budget", "mid-range", "luxury"]
```

Save to `configs/domains/travel.yaml` and use immediately without code changes.

### Multi-Domain Analysis Pipeline

```python
from embeddings.config import DomainConfig
from embeddings.analyzer import ContentAnalyzer

domains = ['addiction_treatment', 'ecommerce', 'real_estate']

for domain_name in domains:
    config = DomainConfig.load(f'configs/domains/{domain_name}.yaml')
    analyzer = ContentAnalyzer(config)
    analyzer.initialize()

    results = analyzer.analyze_entity_coverage(content)
    print(f"{domain_name}: {results.overall_coverage:.2%}")
```

## Performance

- **Embedding Generation**: ~1000 requests/min with caching
- **Content Analysis**: ~100 documents/min per domain
- **Vector Search**: <50ms p95 with pgvector IVFFlat indexes
- **Config Loading**: <10ms cached

## Contributing

We welcome domain config contributions! Submit PRs with new domain YAML files for:

- Legal/law firms
- Financial services
- SaaS products
- Manufacturing
- Hospitality
- Media & publishing

## License

MIT License - see [LICENSE](LICENSE) file.

## Support

- 📖 [Configuration Guide](docs/CONFIG_GUIDE.md)
- 🔄 [Migration Guide](docs/MIGRATION.md)

---

**Built with** OpenAI Embeddings • PostgreSQL pgvector • Python • TypeScript • Next.js
