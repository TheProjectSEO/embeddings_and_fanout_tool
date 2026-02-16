import { NextRequest, NextResponse } from 'next/server'
import { createServerClient } from '@/lib/supabase'
import { getEmbedding } from '@/lib/embeddings'

export const runtime = 'nodejs'
export const maxDuration = 30

/**
 * POST /api/search/semantic
 *
 * Semantic search across all content using vector similarity
 * This enables AI-powered search for finding related content
 */
export async function POST(request: NextRequest) {
  try {
    const { query, limit = 10, contentType, minScore = 0.5 } = await request.json()

    if (!query) {
      return NextResponse.json(
        { error: 'Query is required' },
        { status: 400 }
      )
    }

    // Get embedding for the search query
    const { embedding } = await getEmbedding(query)

    const supabase = createServerClient()

    // Use pgvector for similarity search
    // The <=> operator computes cosine distance (1 - similarity)
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const { data, error } = await (supabase.rpc as any)('match_content', {
      query_embedding: embedding,
      match_threshold: 1 - minScore, // Convert similarity to distance
      match_count: limit,
      content_type_filter: contentType || null,
    })

    if (error) {
      // If the function doesn't exist, fall back to basic query
      console.error('Semantic search error:', error)

      // Fallback: return recent content
      const { data: fallbackData } = await supabase
        .from('content_embeddings')
        .select('url, title, content_type, overall_quality_score')
        .order('analyzed_at', { ascending: false })
        .limit(limit)

      return NextResponse.json({
        results: fallbackData || [],
        fallback: true,
        message: 'Semantic search unavailable, showing recent content',
      })
    }

    return NextResponse.json({
      query,
      results: data,
      count: data?.length || 0,
    })
  } catch (error) {
    console.error('Semantic search error:', error)
    return NextResponse.json(
      { error: 'Search failed' },
      { status: 500 }
    )
  }
}
