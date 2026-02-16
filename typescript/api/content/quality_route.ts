import { NextRequest, NextResponse } from 'next/server'
import { createAdminClient } from '@/lib/supabase'
import {
  analyzePageContent,
  extractTextFromHTML,
  generateContentHash,
} from '@/lib/embeddings'
import type { GPTContentAnalysis } from '@/lib/embeddings'

export const runtime = 'nodejs'
export const maxDuration = 60

// ─── Types ────────────────────────────────────────────────────────

interface CMSPage {
  id: string
  slug: string
  title: string
  page_type: string
  meta_title: string | null
  meta_description: string | null
  status: string | null
  updated_at: string | null
  created_at: string | null
}

interface CachedAnalysis {
  id: string
  page_id: string
  content_hash: string
  url: string
  title: string
  content_type: string
  overall_quality_score: number
  completeness_score: number
  answer_density_score: number
  citation_potential_score: number
  rag_retrieval_score: number
  entity_coverage: Record<string, unknown>
  citation_opportunities: unknown[]
  quality_issues: string[]
  publish_ready: boolean
  primary_keyword: string | null
  ai_analysis: GPTContentAnalysis | null
  word_count: number
  analyzed_at: string
}

interface QualityResult {
  id: string
  pageId: string
  url: string
  title: string
  contentType: string
  overallQualityScore: number
  completenessScore: number
  answerDensityScore: number
  citationPotentialScore: number
  entityCoverageScore: number
  entityCoverage: Record<string, unknown>
  citationOpportunities: unknown[]
  qualityIssues: string[]
  publishReady: boolean
  primaryKeyword: string | null
  wordCount: number
  analyzedAt: string | null
  aiAnalysis: GPTContentAnalysis | null
  hasAnalysis: boolean
}

// ─── Helpers ─────────────────────────────────────────────────────

function slugToUrl(slug: string): string {
  if (!slug || slug === '/') return '/'
  return slug.startsWith('/') ? slug : `/${slug}`
}

// ─── GET: Return pages with cached analysis ───────────────────────

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url)
    const contentType = searchParams.get('contentType')

    const supabase = createAdminClient()

    // Fetch all CMS pages
    let pagesQuery = supabase
      .from('sl_pages')
      .select('id, slug, title, page_type, meta_title, meta_description, status, updated_at, created_at')
      .order('updated_at', { ascending: false })

    if (contentType) {
      pagesQuery = pagesQuery.eq('page_type', contentType)
    }

    const { data: pages, error: pagesError } = await pagesQuery

    if (pagesError) {
      console.error('Pages query error:', pagesError)
      return NextResponse.json({ error: 'Failed to fetch pages' }, { status: 500 })
    }

    if (!pages || pages.length === 0) {
      return NextResponse.json({
        summary: { total: 0, analyzed: 0, publishReady: 0, avgQualityScore: 0, avgCompleteness: 0, avgEntityCoverage: 0 },
        content: [],
      })
    }

    // Fetch cached analyses from content_embeddings
    // Note: ai_analysis, word_count columns added via migration — not in generated types
    const pageIds = pages.map(p => p.id)
    const { data: analyses } = await supabase
      .from('content_embeddings')
      .select('id, page_id, content_hash, url, title, content_type, overall_quality_score, completeness_score, answer_density_score, citation_potential_score, rag_retrieval_score, entity_coverage, citation_opportunities, quality_issues, publish_ready, primary_keyword, ai_analysis, word_count, analyzed_at')
      .in('page_id', pageIds) as { data: CachedAnalysis[] | null; error: unknown }

    // Index analyses by page_id
    const analysisByPage: Record<string, CachedAnalysis> = {}
    if (analyses) {
      for (const a of analyses) {
        analysisByPage[a.page_id] = a
      }
    }

    // Build results
    const content: QualityResult[] = (pages as CMSPage[]).map((page: CMSPage) => {
      const cached = analysisByPage[page.id]

      if (cached && cached.ai_analysis) {
        return {
          id: cached.id,
          pageId: page.id,
          url: slugToUrl(page.slug),
          title: page.title,
          contentType: page.page_type,
          overallQualityScore: cached.overall_quality_score || 0,
          completenessScore: cached.completeness_score || 0,
          answerDensityScore: cached.answer_density_score || 0,
          citationPotentialScore: cached.citation_potential_score || 0,
          entityCoverageScore: (cached.entity_coverage as { overall?: number })?.overall || 0,
          entityCoverage: cached.entity_coverage || {},
          citationOpportunities: cached.citation_opportunities || [],
          qualityIssues: cached.quality_issues || [],
          publishReady: cached.publish_ready || false,
          primaryKeyword: cached.primary_keyword,
          wordCount: cached.word_count || 0,
          analyzedAt: cached.analyzed_at,
          aiAnalysis: cached.ai_analysis,
          hasAnalysis: true,
        }
      }

      // No cached analysis — return page with zero scores
      return {
        id: page.id,
        pageId: page.id,
        url: slugToUrl(page.slug),
        title: page.title,
        contentType: page.page_type,
        overallQualityScore: 0,
        completenessScore: 0,
        answerDensityScore: 0,
        citationPotentialScore: 0,
        entityCoverageScore: 0,
        entityCoverage: {},
        citationOpportunities: [],
        qualityIssues: [],
        publishReady: false,
        primaryKeyword: null,
        wordCount: 0,
        analyzedAt: null,
        aiAnalysis: null,
        hasAnalysis: false,
      }
    })

    // Calculate summary
    const analyzed = content.filter(c => c.hasAnalysis)
    const summary = {
      total: content.length,
      analyzed: analyzed.length,
      publishReady: analyzed.filter(a => a.publishReady).length,
      avgQualityScore: analyzed.length
        ? analyzed.reduce((sum, a) => sum + a.overallQualityScore, 0) / analyzed.length
        : 0,
      avgCompleteness: analyzed.length
        ? analyzed.reduce((sum, a) => sum + a.completenessScore, 0) / analyzed.length
        : 0,
      avgEntityCoverage: analyzed.length
        ? analyzed.reduce((sum, a) => sum + a.entityCoverageScore, 0) / analyzed.length
        : 0,
    }

    return NextResponse.json({ summary, content })
  } catch (error) {
    console.error('Quality API GET error:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}

// ─── POST: Analyze a single page (crawl + GPT analysis) ──────────

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const { pageId } = body

    if (!pageId) {
      return NextResponse.json({ error: 'pageId is required' }, { status: 400 })
    }

    const supabase = createAdminClient()

    // Fetch the page
    const { data: page, error: pageError } = await supabase
      .from('sl_pages')
      .select('id, slug, title, page_type, meta_title, meta_description, status')
      .eq('id', pageId)
      .single()

    if (pageError || !page) {
      return NextResponse.json({ error: 'Page not found' }, { status: 404 })
    }

    // Crawl the live rendered page
    const pageUrl = slugToUrl((page as CMSPage).slug)
    const baseUrl = process.env.NEXT_PUBLIC_SITE_URL
      || (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : 'http://localhost:3000')

    const fullUrl = `${baseUrl}${pageUrl}`

    let htmlContent: string
    try {
      const crawlResponse = await fetch(fullUrl, {
        headers: {
          'User-Agent': 'SoberLivingCMS-ContentAnalyzer/1.0',
          'Accept': 'text/html',
        },
        signal: AbortSignal.timeout(15000),
      })

      if (!crawlResponse.ok) {
        return NextResponse.json(
          { error: `Failed to crawl page: ${crawlResponse.status} ${crawlResponse.statusText}` },
          { status: 502 }
        )
      }

      htmlContent = await crawlResponse.text()
    } catch (crawlError) {
      console.error('Crawl error:', crawlError)
      return NextResponse.json(
        { error: `Failed to crawl page at ${fullUrl}. Make sure the dev server is running.` },
        { status: 502 }
      )
    }

    // Extract text from HTML
    const textContent = extractTextFromHTML(htmlContent)

    if (textContent.length < 50) {
      return NextResponse.json(
        { error: 'Page has very little content. Ensure the page renders content properly.' },
        { status: 422 }
      )
    }

    // Check if content has changed (hash comparison)
    const contentHash = generateContentHash(textContent)

    // ai_analysis column added via migration — not in generated types
    const { data: existing } = await supabase
      .from('content_embeddings')
      .select('content_hash, ai_analysis, overall_quality_score')
      .eq('page_id', pageId)
      .single() as { data: { content_hash: string; ai_analysis: unknown; overall_quality_score: number } | null; error: unknown }

    // If content hasn't changed and we have AI analysis, return cached
    if (existing && existing.content_hash === contentHash && existing.ai_analysis) {
      return NextResponse.json({
        analyzed: true,
        cached: true,
        pageId,
        message: 'Content unchanged, returning cached analysis',
      })
    }

    // Run full analysis: GPT-4o-mini + embeddings
    const cmsPage = page as CMSPage
    const targetKeyword = cmsPage.slug.split('/').pop()?.replace(/-/g, ' ') || cmsPage.title

    const analysis = await analyzePageContent(
      textContent,
      cmsPage.title,
      pageUrl,
      cmsPage.page_type,
      targetKeyword,
    )

    // Store results via upsert RPC
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const rpcParams: Record<string, any> = {
      p_page_id: pageId,
      p_content_hash: analysis.contentHash,
      p_content_type: cmsPage.page_type,
      p_url: pageUrl,
      p_title: cmsPage.title,
      p_embedding: `[${analysis.embedding.join(',')}]`,
      p_completeness_score: analysis.completenessScore,
      p_answer_density_score: analysis.answerDensityScore,
      p_citation_potential_score: analysis.citationPotentialScore,
      p_rag_retrieval_score: analysis.ragRetrievalScore,
      p_overall_quality_score: analysis.overallQualityScore,
      p_entity_coverage: analysis.entityCoverage,
      p_citation_opportunities: analysis.citationOpportunities,
      p_primary_keyword: targetKeyword,
      p_publish_ready: analysis.publishReady,
      p_quality_issues: analysis.qualityIssues,
      p_model_used: 'gpt-4o-mini + text-embedding-3-small',
      p_tokens_used: analysis.tokensUsed,
      p_ai_analysis: analysis.aiAnalysis,
      p_word_count: analysis.wordCount,
      p_crawled_content: textContent.slice(0, 50000),
    }
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const { error: upsertError } = await supabase.rpc('upsert_content_embedding', rpcParams as any)

    if (upsertError) {
      console.error('Upsert error:', upsertError)
      // Still return the analysis even if caching failed
    }

    return NextResponse.json({
      analyzed: true,
      cached: false,
      pageId,
      analysis: {
        overallQualityScore: analysis.overallQualityScore,
        completenessScore: analysis.completenessScore,
        answerDensityScore: analysis.answerDensityScore,
        citationPotentialScore: analysis.citationPotentialScore,
        entityCoverageScore: analysis.entityCoverage.overall,
        wordCount: analysis.wordCount,
        publishReady: analysis.publishReady,
        qualityIssues: analysis.qualityIssues,
        aiAnalysis: analysis.aiAnalysis,
      },
    })
  } catch (error) {
    console.error('Quality API POST error:', error)
    const message = error instanceof Error ? error.message : String(error)

    // Surface OpenAI API key errors clearly
    if (message.includes('API key') || message.includes('401')) {
      return NextResponse.json(
        { error: 'OpenAI API key is invalid or expired. Please update OPENAI_API_KEY in .env.local and restart the server.' },
        { status: 401 }
      )
    }

    return NextResponse.json({ error: message || 'Internal server error' }, { status: 500 })
  }
}
