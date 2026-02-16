# Installation Guide

Quick start guide for setting up the Embeddings & Fanout Query Tool.

## Prerequisites

- Python 3.9+ (for Python client)
- Node.js 18+ (for TypeScript/Next.js client)
- PostgreSQL 14+ with pgvector extension (for Supabase)
- OpenAI API key

## Python Setup

### 1. Install Dependencies

```bash
cd embeddings_and_fanout_tool/python

# Using pip
pip install -r ../requirements.txt

# Or using conda
conda create -n embeddings python=3.10
conda activate embeddings
pip install -r ../requirements.txt
```

### 2. Set Environment Variables

```bash
# Create .env file
cat > .env << 'ENVEOF'
OPENAI_API_KEY=sk-proj-...
ENVEOF
```

### 3. Test Installation

```python
from embeddings.client import EmbeddingClient

client = EmbeddingClient()
result = client.get_embedding("Hello, world!")
print(f"Success! Embedding dimensions: {len(result.embedding)}")
```

## TypeScript/Next.js Setup

### 1. Install Dependencies

```bash
cd embeddings_and_fanout_tool/typescript

# Using npm
npm install

# Or using yarn
yarn install

# Or using pnpm
pnpm install
```

### 2. Set Environment Variables

```bash
# Create .env.local file
cat > .env.local << 'ENVEOF'
OPENAI_API_KEY=sk-proj-...
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
ENVEOF
```

### 3. Copy Files to Your Next.js Project

```bash
# Copy to your Next.js app
cp -r lib/ /path/to/your/nextjs/app/src/lib/
cp -r api/ /path/to/your/nextjs/app/src/app/api/
```

## PostgreSQL/Supabase Setup

### 1. Enable pgvector Extension

In Supabase dashboard or psql:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 2. Run Migration

```bash
# Using Supabase CLI
supabase db push

# Or using psql
psql -h your-host -U postgres -d your-db -f sql/pgvector_fanout_queries.sql
```

### 3. Verify Installation

```sql
-- Check extension
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Check functions
SELECT proname FROM pg_proc WHERE proname LIKE 'match_%';
```

## Quick Test

### Python

```bash
cd python/scripts
python << 'PYEOF'
from embeddings.client import EmbeddingClient

client = EmbeddingClient()
result = client.get_embedding("Test embedding")
print(f"✓ Python client works! Dimensions: {len(result.embedding)}")
print(f"✓ Cache initialized at: {client.cache.db_path if client.cache else 'N/A'}")
PYEOF
```

### TypeScript (in Next.js API route)

```typescript
// pages/api/test-embeddings.ts
import { getEmbedding } from '@/lib/embeddings/client'

export default async function handler(req, res) {
  const { embedding } = await getEmbedding("Test")
  res.json({
    success: true,
    dimensions: embedding.length
  })
}
```

Test: `curl http://localhost:3000/api/test-embeddings`

### SQL

```sql
-- Test vector distance
SELECT
    1 - ('[0.1, 0.2, 0.3]'::vector(3) <=> '[0.1, 0.2, 0.4]'::vector(3)) AS similarity;

-- Should return ~0.99
```

## Troubleshooting

### "No module named 'openai'"
```bash
pip install openai
```

### "pgvector extension not found"
```sql
-- In Supabase dashboard: Database → Extensions → Search for "vector" → Enable
-- Or via SQL:
CREATE EXTENSION vector;
```

### "OpenAI API key not found"
```bash
# Check environment variable
echo $OPENAI_API_KEY

# Or set in .env file
echo 'OPENAI_API_KEY=sk-...' >> .env
```

### Next.js build errors
```bash
# Make sure you're using correct imports
# ✓ Good: import { getEmbedding } from '@/lib/embeddings/client'
# ✗ Bad: import { getEmbedding } from '../../../lib/embeddings/client'
```

## Next Steps

- Read [PYTHON_USAGE.md](docs/PYTHON_USAGE.md) for Python examples
- Read [SQL_FUNCTIONS.md](docs/SQL_FUNCTIONS.md) for SQL reference
- Read [ARCHITECTURE.md](docs/ARCHITECTURE.md) for system design
- See [README.md](README.md) for complete overview
