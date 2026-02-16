# Configuration Guide

Complete reference for creating and customizing domain configuration files.

## Quick Start

Copy an existing config and modify:

```bash
cp configs/domains/addiction_treatment.yaml configs/domains/my_domain.yaml
# Edit my_domain.yaml
# Update configs/default_domain.txt to point to my_domain
```

## YAML Schema

### Required Fields

```yaml
domain:
  name: "my_domain"              # Machine-readable ID (lowercase, underscores)
  display_name: "My Domain"      # Human-readable name
  version: "1.0.0"                # Semantic version

entities:                         # At least one category required
  category_name:
    - "entity 1"
    - "entity 2"
```

### Optional Fields

```yaml
topics:
  topic_category:
    - "topic 1"
    - "topic 2"

questions:
  - "Question 1?"
  - "Question 2?"

citation_patterns:
  pattern_type:
    patterns:
      - "regex pattern 1"
      - "regex pattern 2"
    weight: 0.9
    reason: "Why this pattern matters"

matching:
  profile_fields:
    field_category:
      - name: "field_name"
        type: "integer" # or "text", "enum", "array", "boolean"
        weight: 25
        matching_type: "proximity" # see Matching Types below
        values: ["val1", "val2"] # for enum type only

gpt_prompts:
  system_prompt: |
    Multi-line system prompt for GPT analysis
  analysis_instructions:
    - "Instruction 1"
    - "Instruction 2"

quality:
  publish_ready_threshold: 0.6
  min_word_count: 1500
  entity_coverage_threshold: 0.45
  completeness_threshold: 0.4
  answer_density_threshold: 0.5
  citation_potential_threshold: 0.6
```

## Field Reference

### domain

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ✅ | Machine-readable identifier (e.g., `ecommerce`, `real_estate`) |
| `display_name` | string | ✅ | Human-readable name (e.g., "E-Commerce Product Content") |
| `version` | string | ✅ | Semantic version (e.g., "1.0.0") |

### entities

Nested dictionary of entity categories and their members. Used for entity coverage analysis.

**Example:**
```yaml
entities:
  brands:
    - "Nike athletic footwear"
    - "Adidas sports apparel"
  certifications:
    - "Energy Star certified"
    - "USDA Organic"
```

**Tips:**
- Include synonyms and acronyms in entity strings (e.g., "SAMHSA Substance Abuse Mental Health")
- Group related entities by category (not by product line or geography)
- Use 10-50 entities per category for best results
- Avoid duplicates across categories

### topics

Similar to entities but for topic completeness analysis. Represents themes the content should cover.

**Example:**
```yaml
topics:
  product_info:
    - "product specifications"
    - "dimensions and weight"
  purchasing:
    - "pricing cost information"
    - "shipping delivery options"
```

### questions

List of common questions your content should answer. Used for answer density analysis.

**Example:**
```yaml
questions:
  - "What is the return policy?"
  - "How much does shipping cost?"
  - "Is this product in stock?"
```

**Tips:**
- Write questions as end-users would ask them
- Include 15-30 questions for comprehensive coverage
- Cover informational, navigational, and transactional intent

### citation_patterns

Regular expressions that identify citation-worthy content sections.

**Structure:**
```yaml
citation_patterns:
  pattern_name:
    patterns:
      - "regex pattern 1"
      - "regex pattern 2"
    weight: 0.0-1.0
    reason: "Human-readable explanation"
```

**Built-in Pattern Types:**

| Type | Weight | Use Case |
|------|--------|----------|
| `definition` | 0.9 | Definitions using "X is...", "X refers to..." |
| `statistic` | 0.85 | Statistics with numbers and percentages |
| `list` | 0.8 | Bulleted/numbered lists |
| `process` | 0.75 | Step-by-step processes |
| `comparison` | 0.7 | Comparisons using "versus", "compared to" |
| `authoritative` | 0.95 | Citations of authoritative sources |

**Example (E-commerce):**
```yaml
citation_patterns:
  specification:
    patterns:
      - 'dimensions?: \d+(?:\.\d+)?\s*(?:x|by|×)'
      - 'weight: \d+(?:\.\d+)?\s*(?:lbs?|kg)'
    weight: 0.95
    reason: "Concrete product specifications users need"

  pricing:
    patterns:
      - '\$\d+(?:\.\d{2})?'
      - 'price: \$\d+'
    weight: 0.9
    reason: "Pricing information is critical for purchasing"
```

### matching.profile_fields

Configuration for profile similarity matching (roommates, products, properties, courses, etc.).

**Field Structure:**
```yaml
matching:
  profile_fields:
    category_name:
      - name: "field_name"       # Database column name
        type: "field_type"        # See types below
        weight: 0-100             # Importance in matching
        matching_type: "type"     # See matching types below
        values: []                # For enum type only
```

#### Field Types

| Type | Example | Description |
|------|---------|-------------|
| `integer` | `age`, `bedrooms`, `budget` | Numeric values |
| `text` | `gender`, `category`, `location` | String values |
| `enum` | `skill_level`, `price_range` | Predefined options |
| `array` | `interests`, `amenities` | Lists of values |
| `boolean` | `pet_friendly`, `wheelchair_accessible` | True/false |

#### Matching Types

| Type | Description | Best For |
|------|-------------|----------|
| `exact_bonus` | Full points if exact match, 0 otherwise | Gender, category, location |
| `adjacent_bonus` | Full points if same, half if adjacent enum value | Skill level, price range, recovery stage |
| `exact_or_flexible` | Full points if exact, partial if close | Text fields with some flexibility |
| `overlap_count` | Score based on shared array elements | Interests, hobbies, amenities |
| `proximity` | Score based on numeric closeness | Age, price, bedrooms, days sober |

**Example (Real Estate):**
```yaml
matching:
  profile_fields:
    requirements:
      - name: "bedrooms"
        type: "integer"
        weight: 30
        matching_type: "proximity" # 3br vs 3br = full score, 3br vs 4br = partial

      - name: "price_max"
        type: "integer"
        weight: 35
        matching_type: "proximity" # $400k vs $410k = high score

    preferences:
      - name: "property_type"
        type: "enum"
        weight: 25
        matching_type: "exact_or_flexible"
        values:
          - "single_family"
          - "condo"
          - "townhouse"

      - name: "desired_amenities"
        type: "array"
        weight: 20
        matching_type: "overlap_count" # More shared amenities = higher score
```

### gpt_prompts

System prompts and instructions for GPT-4 content analysis.

```yaml
gpt_prompts:
  system_prompt: |
    You are an expert analyst specializing in [domain].
    Your role is to evaluate content quality and identify opportunities.

    Focus areas:
    - [Focus area 1]
    - [Focus area 2]

  analysis_instructions:
    - "Evaluate [aspect 1]"
    - "Identify [aspect 2]"
    - "Assess [aspect 3]"
```

### quality

Thresholds for determining content quality and publish-readiness.

```yaml
quality:
  publish_ready_threshold: 0.6      # Overall score needed to publish
  min_word_count: 1500               # Minimum content length
  entity_coverage_threshold: 0.45    # Min entity coverage score
  completeness_threshold: 0.4        # Min topic completeness score
  answer_density_threshold: 0.5      # Min question answering score
  citation_potential_threshold: 0.6  # Min citation readiness score
```

**Recommended Thresholds by Industry:**

| Industry | Publish Ready | Min Words | Entity Coverage |
|----------|---------------|-----------|-----------------|
| Healthcare (YMYL) | 0.6 | 1500 | 0.45 |
| E-commerce | 0.7 | 300 | 0.50 |
| Real Estate | 0.75 | 400 | 0.55 |
| Education | 0.65 | 500 | 0.50 |
| SaaS/Tech | 0.65 | 800 | 0.40 |

## Example Configs by Industry

### Minimal Config (E-commerce)

```yaml
domain:
  name: "ecommerce_minimal"
  display_name: "E-Commerce (Minimal)"
  version: "1.0.0"

entities:
  brands:
    - "Nike"
    - "Adidas"

topics:
  product_info:
    - "specifications"
    - "pricing"

questions:
  - "What is the price?"
  - "Is this in stock?"
```

### Complete Config (Healthcare)

See `configs/domains/addiction_treatment.yaml` for a full example with all sections.

## Validation

### Python Validation

```python
from embeddings.config import DomainConfig

try:
    config = DomainConfig.load('configs/domains/my_domain.yaml')
    print(f"✅ Config valid: {config.get_display_name()}")
except ValueError as e:
    print(f"❌ Invalid config: {e}")
except FileNotFoundError as e:
    print(f"❌ File not found: {e}")
```

### JSON Schema Validation

Use `configs/schemas/domain_config.schema.json` with any JSON Schema validator:

```bash
npm install -g ajv-cli
ajv validate -s configs/schemas/domain_config.schema.json -d configs/domains/my_domain.yaml
```

## Best Practices

### Entity Selection

✅ **DO:**
- Include industry-specific terminology
- Add common misspellings and variations
- Group by semantic category
- Include acronyms alongside full names

❌ **DON'T:**
- Duplicate entities across categories
- Use overly broad categories ("misc", "other")
- Include thousands of entities (diminishing returns after ~50 per category)

### Topic Organization

✅ **DO:**
- Organize by user intent (informational, navigational, transactional)
- Cover the full funnel (awareness, consideration, decision)
- Include practical and conceptual topics

❌ **DON'T:**
- Mix granularities (e.g., "clothing" and "blue cotton t-shirt")
- Create single-topic categories

### Question Writing

✅ **DO:**
- Write as users would naturally ask
- Cover all common customer objections
- Include price, timing, and process questions

❌ **DON'T:**
- Write yes/no questions without context
- Use industry jargon users wouldn't know
- Duplicate similar questions

### Matching Configuration

✅ **DO:**
- Set weights based on business importance
- Use `proximity` for numeric ranges
- Use `overlap_count` for multi-select preferences

❌ **DON'T:**
- Sum weights to exactly 100 (they're relative)
- Use `exact_bonus` for numeric fields
- Use `proximity` for categorical fields

## Testing Your Config

### 1. Validate Schema

```python
from embeddings.config import DomainConfig
config = DomainConfig.load('configs/domains/my_domain.yaml')
```

### 2. Test Entity Coverage

```python
from embeddings.analyzer import ContentAnalyzer

analyzer = ContentAnalyzer(config)
analyzer.initialize()

result = analyzer.analyze_entity_coverage(test_content)
print(f"Coverage: {result.overall_coverage:.2%}")
print(f"Present: {len(result.present_entities)}")
print(f"Missing: {len(result.missing_entities)}")
```

### 3. Test Matching Logic

```python
from embeddings.client import EmbeddingClient

client = EmbeddingClient()
profile1_embedding = client.get_embedding(profile1_text).embedding
profile2_embedding = client.get_embedding(profile2_text).embedding

# Then use SQL match_profiles() or TypeScript GenericProfileMatcher
```

## Troubleshooting

### "Missing required field: domain"
- Ensure `domain`, `name`, `display_name`, and `version` are present

### "Missing required field: entities"
- At least one entity category is required
- Ensure `entities` is a dictionary with at least one key

### "Invalid filter field name"
- SQL field names must match `^[a-zA-Z_][a-zA-Z0-9_]*$`
- No spaces, special characters, or SQL keywords

### Zero entity coverage on known-good content
- Check entity strings include variations/synonyms
- Ensure content actually mentions the entities
- Lower `coverage_threshold` parameter

## Version History

- `1.0.0` - Initial domain-agnostic config system
- Addiction treatment, e-commerce, real estate, and education examples

## Support

- JSON Schema: `configs/schemas/domain_config.schema.json`
- Example Configs: `configs/domains/`
- Migration Guide: [MIGRATION.md](MIGRATION.md)
