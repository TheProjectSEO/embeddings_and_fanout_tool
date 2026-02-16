# Migration Guide

This guide helps you migrate from the hardcoded addiction treatment version to the new domain-agnostic configuration system.

## TL;DR

**Zero breaking changes.** Your existing code continues to work without modifications because:

- Default config is `addiction_treatment.yaml` (same as hardcoded values)
- All SQL functions (`match_roommates`, `match_peers`) remain unchanged
- Python and TypeScript APIs are backward compatible

## What Changed?

### Before (Hardcoded)

```python
# Python - hardcoded in source
from embeddings.analysis.entities import DEFAULT_ENTITY_TAXONOMY

# Always uses addiction treatment entities
analyze_entity_coverage(content, DEFAULT_ENTITY_TAXONOMY)
```

```sql
-- SQL - hardcoded return columns
SELECT * FROM match_roommates(...)
-- Returns: profile_id, primary_substance, days_sober, recovery_stage, etc.
```

### After (Configurable)

```python
# Python - loads from config
from embeddings.config import DomainConfig
from embeddings.analyzer import ContentAnalyzer

config = DomainConfig.get_default()  # Still addiction_treatment by default
analyzer = ContentAnalyzer(config)
analyzer.initialize()
results = analyzer.analyze_entity_coverage(content)
```

```sql
-- SQL - new generic function
SELECT * FROM match_profiles(...)
-- Returns: profile_id, entity_id, profile_data (JSONB), similarity_score

-- Old function still works (calls generic function internally)
SELECT * FROM match_roommates(...)
-- Returns: Same columns as before
```

## Migration Steps

### Step 1: No Action Required (Use Defaults)

If you're happy with addiction treatment domain, **do nothing**. Your code works as-is.

### Step 2: Optional - Switch to New APIs

#### Python

**Old way (still works):**
```python
from embeddings.analysis.entities import analyze_entity_coverage, DEFAULT_ENTITY_TAXONOMY
from embeddings.client import EmbeddingClient

client = EmbeddingClient()
entity_embeddings = {}
for category, entities in DEFAULT_ENTITY_TAXONOMY.items():
    results = client.get_embeddings_batch(entities)
    entity_embeddings[category] = {e: r.embedding for e, r in zip(entities, results)}

result = analyze_entity_coverage(content, entity_embeddings)
```

**New way (recommended):**
```python
from embeddings.config import DomainConfig
from embeddings.analyzer import ContentAnalyzer

config = DomainConfig.get_default()  # or DomainConfig.load('path/to/config.yaml')
analyzer = ContentAnalyzer(config)
analyzer.initialize()  # Generates all embeddings once

result = analyzer.analyze_entity_coverage(content)
```

**Benefits:**
- Single initialization instead of per-analysis embedding generation
- Easy domain switching via config parameter
- Cleaner code with factory pattern

#### SQL

**Old way (still works):**
```sql
SELECT * FROM match_roommates(
    query_embedding := $1,
    p_site_id := $2,
    exclude_profile_id := $3,
    match_limit := 10
);
```

**New way (for new domains):**
```sql
SELECT * FROM match_profiles(
    query_embedding := $1,
    p_filter_value := $2,
    p_filter_field := 'site_id',
    p_match_status_field := 'seeking_roommate',
    exclude_profile_id := $3,
    match_limit := 10
);
```

**Benefits:**
- Works with any domain/table structure
- Returns JSONB for flexible client-side processing
- Dynamic field filtering

### Step 3: Create Custom Domain (Optional)

If you need to analyze content for a different industry:

1. **Create config file:**

```yaml
# configs/domains/my_domain.yaml
domain:
  name: "my_domain"
  display_name: "My Custom Domain"
  version: "1.0.0"

entities:
  my_category:
    - "entity 1"
    - "entity 2"

topics:
  my_topics:
    - "topic 1"
    - "topic 2"

questions:
  - "Question 1?"
  - "Question 2?"

# ... see CONFIG_GUIDE.md for full schema
```

2. **Use it:**

```python
config = DomainConfig.load('configs/domains/my_domain.yaml')
analyzer = ContentAnalyzer(config)
analyzer.initialize()
```

## FAQ

### Q: Will my existing Python scripts break?

**A:** No. Scripts using `DEFAULT_ENTITY_TAXONOMY`, `DEFAULT_ADDICTION_TOPICS`, and `DEFAULT_ADDICTION_QUESTIONS` continue working. These constants still exist in the source files.

### Q: Will my SQL functions break?

**A:** No. `match_roommates()` and `match_peers()` functions are unchanged. They now call the generic `match_profiles()` internally, but their signatures and return types are identical.

### Q: Do I need to update my database?

**A:** Only if you want to use generic matching for new domains. Run the updated SQL migration to add `match_profiles()`. Existing functions remain untouched.

### Q: Can I use multiple domains simultaneously?

**A:** Yes. Create separate `ContentAnalyzer` instances with different configs:

```python
addiction_config = DomainConfig.load('configs/domains/addiction_treatment.yaml')
ecommerce_config = DomainConfig.load('configs/domains/ecommerce.yaml')

addiction_analyzer = ContentAnalyzer(addiction_config)
ecommerce_analyzer = ContentAnalyzer(ecommerce_config)

addiction_analyzer.initialize()
ecommerce_analyzer.initialize()

# Analyze same content with different lenses
addiction_results = addiction_analyzer.analyze_all(content, text)
ecommerce_results = ecommerce_analyzer.analyze_all(content, text)
```

### Q: What if I customized the hardcoded constants?

**A:** Extract your customizations to a YAML config:

1. Copy `configs/domains/addiction_treatment.yaml` to `configs/domains/my_custom_addiction.yaml`
2. Modify the YAML file with your custom entities/topics/questions
3. Update `configs/default_domain.txt` to point to `my_custom_addiction`
4. Restart your application

No code changes needed.

### Q: How do I validate my config?

**A:** Python will validate on load:

```python
try:
    config = DomainConfig.load('configs/domains/my_domain.yaml')
    print("✅ Config valid")
except ValueError as e:
    print(f"❌ Config invalid: {e}")
```

Or use JSON Schema validation with `domain_config.schema.json`.

### Q: Can I switch back to hardcoded values?

**A:** Yes. The hardcoded constants in `analysis/entities.py`, `analysis/completeness.py`, etc. remain in the codebase. You can continue using them directly if you prefer.

### Q: What's the performance impact?

**A:** Config loading adds <10ms (cached). Embedding generation is identical. Analysis is identical. No performance regression.

### Q: Do I need to update TypeScript?

**A:** Only if you want config-driven matching. Existing hardcoded values in `typescript/lib/embeddings/client.ts` still work.

To use configs in TypeScript:

```bash
npm install js-yaml @types/js-yaml
```

```typescript
import { DomainConfigLoader } from '@/lib/config/domain-config'

const config = DomainConfigLoader.getDefault()
// or
const config = DomainConfigLoader.load('configs/domains/ecommerce.yaml')
```

### Q: Where are the hardcoded values now?

**A:** They were extracted to `configs/domains/addiction_treatment.yaml` but remain in source code as defaults for backward compatibility:

- `python/embeddings/analysis/entities.py` → `DEFAULT_ENTITY_TAXONOMY`
- `python/embeddings/analysis/completeness.py` → `DEFAULT_ADDICTION_TOPICS`
- `python/embeddings/analysis/answer_density.py` → `DEFAULT_ADDICTION_QUESTIONS`
- `python/embeddings/analysis/citations.py` → `CITATION_PATTERNS`

## Upgrade Checklist

- [ ] Update `requirements.txt` (adds `pyyaml>=6.0.0`)
- [ ] Run `pip install -r requirements.txt`
- [ ] (Optional) Run SQL migration to add `match_profiles()` function
- [ ] (Optional) Update code to use `ContentAnalyzer` for cleaner API
- [ ] (Optional) Create custom domain config if targeting new industry
- [ ] Test existing functionality to ensure no regressions

## Rollback Plan

If you encounter issues:

1. **Python**: Remove YAML config usage, revert to direct constant imports
2. **SQL**: Keep using `match_roommates()` and `match_peers()` (never breaks)
3. **TypeScript**: Continue using hardcoded `ENTITY_TAXONOMY` in source

No data migration needed. No database changes required. Pure code rollback.

## Support

If you encounter issues during migration:

1. Check error messages - config validation provides clear feedback
2. Review [CONFIG_GUIDE.md](CONFIG_GUIDE.md) for YAML schema reference
3. Compare your config against example configs in `configs/domains/`
4. Open an issue with your config file and error message

## Summary

| Component | Breaking Change? | Action Required |
|-----------|------------------|----------------|
| Python API | ❌ No | None (optional refactor to `ContentAnalyzer`) |
| TypeScript | ❌ No | None (optional config loader integration) |
| SQL Functions | ❌ No | None (new `match_profiles` available if needed) |
| Database Schema | ❌ No | None |
| Configuration | ✅ Yes (new feature) | Optional (defaults work out-of-box) |

**Bottom line:** Upgrade safely. Test optionally. Rollback easily.
