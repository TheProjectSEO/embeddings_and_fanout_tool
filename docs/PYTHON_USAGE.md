# Python Client Usage Guide

Complete guide to using the Python embeddings client with caching, batch processing, and content analysis.

## Installation

```bash
pip install openai numpy
```

## Basic Usage

### Initialize Client

```python
from embeddings.client import EmbeddingClient

# Initialize with default settings
client = EmbeddingClient()

# Custom configuration
client = EmbeddingClient(
    api_key="sk-...",  # Optional, reads from OPENAI_API_KEY env var
    model="text-embedding-3-large",
    dimensions=3072,
    use_cache=True,
    cache_path="./custom_cache.db"
)
```

### Single Embedding

```python
# Generate single embedding
result = client.get_embedding("Your text here")

print(f"Text: {result.text}")
print(f"Embedding dimensions: {len(result.embedding)}")
print(f"Model: {result.model}")
print(f"Tokens used: {result.token_count}")
print(f"Content hash: {result.content_hash}")
print(f"Created at: {result.created_at}")

# Access embedding vector
embedding_vector = result.embedding  # list[float]
print(f"First 5 dimensions: {embedding_vector[:5]}")
```

### Batch Embeddings

```python
texts = [
    "This is the first text to embed",
    "This is the second text to embed",
    "This is the third text to embed"
]

# Generate embeddings in batch
results = client.get_embeddings_batch(texts, show_progress=True)

for i, result in enumerate(results):
    print(f"Text {i+1}: {result.text[:50]}...")
    print(f"  Embedding: {result.embedding[:3]}...")
    print(f"  Tokens: {result.token_count}")
```

**Output**:
```
Cache hits: 0, API calls needed: 3
Processing batch 1/1
Text 1: This is the first text to embed...
  Embedding: [0.123, -0.456, 0.789]...
  Tokens: 8
...
```

## Similarity Search

### Cosine Similarity

```python
# Get embeddings for two texts
result1 = client.get_embedding("Machine learning and AI")
result2 = client.get_embedding("Artificial intelligence and neural networks")
result3 = client.get_embedding("Cooking recipes for dinner")

# Compute similarity
sim_1_2 = client.compute_similarity(result1.embedding, result2.embedding)
sim_1_3 = client.compute_similarity(result1.embedding, result3.embedding)

print(f"Similarity (AI vs AI): {sim_1_2:.4f}")  # High (0.8+)
print(f"Similarity (AI vs Cooking): {sim_1_3:.4f}")  # Low (0.2-0.4)
```

### Find Most Similar

```python
# Query embedding
query = "What is cognitive behavioral therapy?"
query_result = client.get_embedding(query)

# Database of embeddings (from your content)
content_embeddings = [
    client.get_embedding("CBT is a type of psychotherapy..."),
    client.get_embedding("Dialectical behavior therapy focuses on..."),
    client.get_embedding("Medication assisted treatment uses..."),
    client.get_embedding("Sober living houses provide..."),
]

# Find top 3 most similar
top_matches = client.find_most_similar(
    query_embedding=query_result.embedding,
    embeddings=[e.embedding for e in content_embeddings],
    top_k=3
)

for rank, (idx, score) in enumerate(top_matches, 1):
    print(f"{rank}. Index {idx}: {score:.4f}")
```

**Output**:
```
1. Index 0: 0.8923  # CBT article
2. Index 1: 0.7234  # DBT article
3. Index 2: 0.6543  # MAT article
```

## Caching

### Cache Statistics

```python
# Generate some embeddings
for i in range(10):
    client.get_embedding(f"Sample text {i}")

# Get usage stats
stats = client.get_usage_stats()

print(f"API calls: {stats['api_calls']}")
print(f"Cache hits: {stats['cache_hits']}")
print(f"Tokens used: {stats['tokens_used']}")
print(f"Estimated cost: {stats['estimated_cost']}")

if 'cache_stats' in stats:
    cache = stats['cache_stats']
    print(f"\nCache Statistics:")
    print(f"  Total embeddings: {cache['total_embeddings']}")
    print(f"  Total cache hits: {cache['total_cache_hits']}")
    print(f"  Estimated savings: {cache['estimated_savings']}")
```

### Manually Managing Cache

```python
from embeddings.cache import EmbeddingCache

cache = EmbeddingCache()

# Check if text is cached
exists = cache.exists("Your text", model="text-embedding-3-large")
print(f"In cache: {exists}")

# Get cached embedding
cached = cache.get("Your text", model="text-embedding-3-large")
if cached:
    print(f"Found cached: {cached.embedding[:3]}...")

# Clear cache for specific model
deleted = cache.clear(model="text-embedding-3-large")
print(f"Deleted {deleted} embeddings")

# Prune old embeddings (not accessed in 30 days)
pruned = cache.prune_old(days=30)
print(f"Pruned {pruned} old embeddings")
```

## Batch Processing Large Datasets

### From CSV

```python
import csv
from embeddings.client import EmbeddingClient
from embeddings.models import ContentEmbedding

client = EmbeddingClient()

# Load content from CSV
content_items = []
with open('content.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        content_items.append({
            'url': row['URL'],
            'title': row['Title'],
            'content': row['Content'],
            'target_keyword': row['Target Keyword']
        })

print(f"Loaded {len(content_items)} items")

# Prepare texts for embedding
texts = []
for item in content_items:
    # Combine title and content for richer embedding
    text = f"{item['title']}\n\n{item['content']}"
    texts.append(text[:8000])  # Truncate to ~8000 chars

# Generate embeddings in batch
print("Generating embeddings...")
results = client.get_embeddings_batch(texts, show_progress=True)

# Create ContentEmbedding objects
embeddings = []
for item, result in zip(content_items, results):
    embedding = ContentEmbedding(
        url=item['url'],
        title=item['title'],
        content=item['content'][:5000],
        embedding=result.embedding,
        target_keyword=item['target_keyword']
    )
    embeddings.append(embedding)

# Save to JSON
import json
with open('embeddings_output.json', 'w') as f:
    data = {
        'count': len(embeddings),
        'embeddings': [e.to_dict() for e in embeddings]
    }
    json.dump(data, f, indent=2)

print(f"Saved {len(embeddings)} embeddings to embeddings_output.json")
```

### Using the Provided Script

```bash
# Generate embeddings from content_ops CSV
python scripts/generate_embeddings.py \
  --content-csv output/content_ops_final.csv \
  --output-dir output \
  --api-key sk-...

# Skip cache (re-embed everything)
python scripts/generate_embeddings.py \
  --content-csv output/content_ops_final.csv \
  --no-cache

# With keywords CSV
python scripts/generate_embeddings.py \
  --content-csv output/content_ops_final.csv \
  --keywords-csv output/keywords.csv
```

## Content Analysis

### Keyword Clustering

```python
from embeddings.analysis.clustering import cluster_keywords

# Your keyword embeddings
keyword_embeddings = [
    KeywordEmbedding(keyword="rehab centers", embedding=[...], search_volume=5400),
    KeywordEmbedding(keyword="drug rehab", embedding=[...], search_volume=8100),
    KeywordEmbedding(keyword="sober living", embedding=[...], search_volume=2900),
    # ... more keywords
]

# Cluster into 5 groups
clusters = cluster_keywords(
    keyword_embeddings=keyword_embeddings,
    n_clusters=5,
    client=client
)

for cluster in clusters:
    print(f"Cluster {cluster.cluster_id}: {cluster.topic_label}")
    print(f"  Centroid: {cluster.centroid_keyword}")
    print(f"  Avg similarity: {cluster.avg_similarity:.3f}")
    print(f"  Keywords: {', '.join(cluster.keywords[:5])}...")
```

### Entity Coverage Analysis

```python
from embeddings.analysis.entities import analyze_entity_coverage

content = """
Cognitive behavioral therapy (CBT) is an evidence-based treatment approach
recommended by SAMHSA and NIDA for substance use disorders. At our facility,
we use CBT in combination with medication assisted treatment (MAT) including
Suboxone and Vivitrol for opioid use disorder (OUD).
"""

result = analyze_entity_coverage(
    content=content,
    url="/treatment/cognitive-behavioral-therapy",
    client=client
)

print(f"Overall coverage: {result.overall_coverage:.2%}")
print(f"Organizations: {result.entity_coverage['organizations']:.2%}")
print(f"Treatments: {result.entity_coverage['treatment_modalities']:.2%}")
print(f"\nPresent entities: {', '.join(result.present_entities[:10])}")
print(f"\nMissing entities: {', '.join(result.missing_entities[:5])}")
print(f"\nSuggestions:")
for suggestion in result.entity_suggestions:
    print(f"  - {suggestion}")
```

### Answer Density Analysis

```python
from embeddings.analysis.answer_density import analyze_answer_density

content = """
What is cognitive behavioral therapy?

CBT is a type of psychotherapy that helps patients identify and change
negative thought patterns and behaviors. It is commonly used to treat
depression, anxiety, and substance use disorders.

How does CBT work?

CBT works by helping patients recognize automatic negative thoughts,
challenge these thoughts, and replace them with more balanced thinking.
"""

result = analyze_answer_density(
    content=content,
    url="/faq/what-is-cbt",
    client=client
)

print(f"Answer density: {result.answer_density_score:.2%}")
print(f"\nQuestions answered:")
for q in result.questions_answered:
    print(f"  - {q}")

print(f"\nQuestions unanswered:")
for q in result.questions_unanswered:
    print(f"  - {q}")

print(f"\nImprovements:")
for suggestion in result.improvement_suggestions:
    print(f"  - {suggestion}")
```

### Citation Opportunities

```python
from embeddings.analysis.citations import find_citation_opportunities

content = """
According to research published by NIDA, 40-60% of individuals in recovery
will experience at least one relapse. Studies indicate that medication
assisted treatment reduces relapse rates by up to 50% compared to
behavioral therapy alone.
"""

result = find_citation_opportunities(
    content=content,
    url="/research/relapse-statistics",
    client=client
)

print(f"Citation potential: {result.total_citation_potential:.2%}")
print(f"\nTop opportunities:")
for opp in result.opportunities[:5]:
    print(f"  Score: {opp.citation_score:.2f}")
    print(f"  Text: {opp.section_text[:100]}...")
    print(f"  Reason: {opp.reason}")
    print(f"  Format: {opp.suggested_format}\n")
```

### RAG Chunk Optimization

```python
from embeddings.analysis.rag import analyze_rag_chunks

content = """
[Long article content with multiple sections...]
"""

result = analyze_rag_chunks(
    content=content,
    url="/articles/comprehensive-guide",
    client=client,
    chunk_size=500,  # characters
    overlap=100
)

print(f"Average retrieval score: {result.avg_retrieval_score:.2%}")
print(f"\nChunk scores:")
for i, chunk_info in enumerate(result.chunk_scores[:5], 1):
    print(f"  Chunk {i}: {chunk_info['score']:.2f}")
    print(f"    Preview: {chunk_info['text'][:80]}...")
    print(f"    Issues: {', '.join(chunk_info['issues']) if chunk_info['issues'] else 'None'}")

print(f"\nBoundary suggestions:")
for suggestion in result.boundary_suggestions:
    print(f"  - {suggestion}")
```

## Complete Analysis Pipeline

```python
from embeddings.client import EmbeddingClient
from embeddings.analysis import run_full_analysis

client = EmbeddingClient()

# Load embeddings from generated JSON
import json
with open('embeddings_output.json', 'r') as f:
    data = json.load(f)

content_embeddings = [
    ContentEmbedding.from_dict(e) for e in data['embeddings']
]

# Run full analysis
analysis_result = run_full_analysis(
    content_embeddings=content_embeddings,
    keyword_embeddings=[],  # Optional
    client=client
)

# Save analysis results
with open('analysis_results.json', 'w') as f:
    json.dump(analysis_result.to_dict(), f, indent=2)

print(f"Analysis complete!")
print(f"  Content items analyzed: {analysis_result.content_count}")
print(f"  Keyword clusters: {len(analysis_result.keyword_clusters)}")
print(f"  Pages with low completeness: {len([r for r in analysis_result.completeness_results if r.completeness_score < 0.6])}")
print(f"  Pages needing citations: {len([r for r in analysis_result.citation_results if r.total_citation_potential < 0.5])}")
```

## Advanced: Custom Analysis

```python
from embeddings.client import EmbeddingClient
from embeddings.models import EmbeddingResult
import numpy as np

client = EmbeddingClient()

class CustomAnalyzer:
    def __init__(self, client: EmbeddingClient):
        self.client = client

    def semantic_diversity(self, texts: list[str]) -> float:
        """
        Measure semantic diversity of a set of texts.
        Higher score = more diverse topics covered.
        """
        # Generate embeddings
        results = self.client.get_embeddings_batch(texts)
        embeddings = [r.embedding for r in results]

        # Compute pairwise similarities
        similarities = []
        for i in range(len(embeddings)):
            for j in range(i+1, len(embeddings)):
                sim = self.client.compute_similarity(embeddings[i], embeddings[j])
                similarities.append(sim)

        # Average dissimilarity
        avg_similarity = np.mean(similarities)
        diversity = 1 - avg_similarity

        return diversity

    def topic_coverage(self, content_texts: list[str], target_topics: list[str]) -> dict:
        """
        Measure how well content covers target topics.
        """
        # Embed content and topics
        content_results = self.client.get_embeddings_batch(content_texts)
        topic_results = self.client.get_embeddings_batch(target_topics)

        coverage = {}
        for topic, topic_emb in zip(target_topics, topic_results):
            # Find best matching content for this topic
            best_match = 0.0
            for content_emb in content_results:
                sim = self.client.compute_similarity(topic_emb.embedding, content_emb.embedding)
                best_match = max(best_match, sim)

            coverage[topic] = best_match

        return coverage

# Usage
analyzer = CustomAnalyzer(client)

pages = [
    "Article about CBT therapy",
    "Article about DBT therapy",
    "Article about MAT treatment",
    "Article about sober living homes"
]

diversity = analyzer.semantic_diversity(pages)
print(f"Content diversity: {diversity:.2%}")

topics = [
    "cognitive behavioral therapy",
    "medication assisted treatment",
    "12-step programs",
    "dual diagnosis treatment"
]

coverage = analyzer.topic_coverage(pages, topics)
for topic, score in coverage.items():
    print(f"{topic}: {score:.2%} coverage")
```

## Performance Tips

### 1. Use Batch Processing
```python
# ❌ Slow - one API call per text
for text in texts:
    result = client.get_embedding(text)

# ✅ Fast - batch API calls
results = client.get_embeddings_batch(texts)
```

### 2. Enable Caching
```python
# ✅ Always enable caching for cost savings
client = EmbeddingClient(use_cache=True)
```

### 3. Truncate Long Texts
```python
# Embedding models have token limits
# Truncate to ~8000 characters (safe for most models)
texts = [text[:8000] for text in long_texts]
```

### 4. Monitor Usage
```python
# Check stats periodically
stats = client.get_usage_stats()
if stats['tokens_used'] > 1_000_000:
    print("Warning: High token usage!")
```

## Error Handling

```python
from openai import OpenAIError

try:
    result = client.get_embedding("Your text")
except OpenAIError as e:
    print(f"OpenAI API error: {e}")
except ValueError as e:
    print(f"Invalid input: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Environment Setup

### .env File

```bash
# .env
OPENAI_API_KEY=sk-proj-...
```

### Python Code

```python
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# Now client will auto-detect API key
client = EmbeddingClient()
```
