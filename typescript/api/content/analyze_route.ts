import { NextRequest, NextResponse } from 'next/server'
import { createServerClient } from '@/lib/supabase'
import { analyzeContent, generateContentHash } from '@/lib/embeddings'
import type { Database } from '@/types/supabase'

export const runtime = 'nodejs'
export const maxDuration = 60 // Allow up to 60 seconds for embedding generation

type ContentEmbedding = Database['public']['Tables']['content_embeddings']['Row']

interface AnalyzeRequest {
  content: string
  title: string
  targetKeyword: string
  url?: string
  contentType?: 'page' | 'drug' | 'location' | 'faq'
  pageId?: string
  skipCache?: boolean
}

export async function POST(request: NextRequest) {
  try {
    const body: AnalyzeRequest = await request.json()

    // Validate required fields
    if (!body.content || !body.title || !body.targetKeyword) {
      return NextResponse.json(
        { error: 'Missing required fields: content, title, targetKeyword' },
        { status: 400 }
      )
    }

    const supabase = createServerClient()
    const contentHash = generateContentHash(body.content)

    // Check cache if not skipping
    if (!body.skipCache) {
      const { data } = await supabase
        .from('content_embeddings')
        .select('*')
        .eq('content_hash', contentHash)
        .single()

      const cached = data as ContentEmbedding | null

      if (cached) {
        return NextResponse.json({
          cached: true,
          analysis: {
            completenessScore: cached.completeness_score,
            answerDensityScore: cached.answer_density_score,
            citationPotentialScore: cached.citation_potential_score,
            ragRetrievalScore: cached.rag_retrieval_score,
            overallQualityScore: cached.overall_quality_score,
            entityCoverage: cached.entity_coverage,
            citationOpportunities: cached.citation_opportunities,
            qualityIssues: cached.quality_issues,
            publishReady: cached.publish_ready,
            analyzedAt: cached.analyzed_at,
          },
        })
      }
    }

    // Run full analysis
    const analysis = await analyzeContent(
      body.content,
      body.title,
      body.targetKeyword
    )

    // Store in database using raw SQL to handle vector type
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const { error: insertError } = await (supabase.rpc as any)('upsert_content_embedding', {
      p_page_id: body.pageId || null,
      p_content_hash: analysis.contentHash,
      p_content_type: body.contentType || 'page',
      p_url: body.url || null,
      p_title: body.title,
      p_embedding: analysis.embedding,
      p_completeness_score: analysis.completenessScore,
      p_answer_density_score: analysis.answerDensityScore,
      p_citation_potential_score: analysis.citationPotentialScore,
      p_rag_retrieval_score: analysis.ragRetrievalScore,
      p_overall_quality_score: analysis.overallQualityScore,
      p_entity_coverage: analysis.entityCoverage,
      p_citation_opportunities: analysis.citationOpportunities,
      p_primary_keyword: body.targetKeyword,
      p_publish_ready: analysis.publishReady,
      p_quality_issues: analysis.qualityIssues,
    })

    if (insertError) {
      console.error('Failed to store embedding:', insertError)
      // Continue even if storage fails
    }

    return NextResponse.json({
      cached: false,
      analysis: {
        completenessScore: analysis.completenessScore,
        answerDensityScore: analysis.answerDensityScore,
        citationPotentialScore: analysis.citationPotentialScore,
        ragRetrievalScore: analysis.ragRetrievalScore,
        overallQualityScore: analysis.overallQualityScore,
        entityCoverage: analysis.entityCoverage,
        citationOpportunities: analysis.citationOpportunities,
        qualityIssues: analysis.qualityIssues,
        publishReady: analysis.publishReady,
      },
    })
  } catch (error) {
    console.error('Analysis error:', error)
    return NextResponse.json(
      { error: 'Failed to analyze content' },
      { status: 500 }
    )
  }
}
