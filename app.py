#!/usr/bin/env python3
"""
Simple Streamlit front-end for testing domain-agnostic content analysis.

Run with: streamlit run app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Add python directory to path
sys.path.insert(0, str(Path(__file__).parent / 'python'))

from embeddings.config import DomainConfig
from embeddings.analyzer import ContentAnalyzer
from embeddings.client import EmbeddingClient

# Page config
st.set_page_config(
    page_title="Domain-Agnostic Content Analyzer",
    page_icon="🔍",
    layout="wide"
)

# Title
st.title("🔍 Domain-Agnostic Content Analyzer")
st.markdown("Analyze content quality across different industries using AI embeddings")

# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")

    # Domain selection
    domain_options = {
        "Addiction Treatment & Recovery": "configs/domains/addiction_treatment.yaml",
        "E-Commerce Product Content": "configs/domains/ecommerce.yaml",
        "Real Estate & Property Listings": "configs/domains/real_estate.yaml",
        "Education & Online Learning": "configs/domains/education.yaml"
    }

    selected_domain_name = st.selectbox(
        "Select Domain",
        options=list(domain_options.keys()),
        help="Choose the industry domain for analysis"
    )

    config_path = domain_options[selected_domain_name]

    # API Key input
    api_key = st.text_input(
        "OpenAI API Key",
        type="password",
        help="Required for generating embeddings. Get one at platform.openai.com"
    )

    st.divider()

    # Show domain info
    try:
        config = DomainConfig.load(config_path)
        st.markdown("**Domain Info:**")
        st.markdown(f"- Entities: {sum(len(v) for v in config.get_entities().values())}")
        st.markdown(f"- Topics: {sum(len(v) for v in config.get_topics().values())}")
        st.markdown(f"- Questions: {len(config.get_questions())}")

        # Show thresholds
        quality = config.get_quality_thresholds()
        st.markdown("**Quality Thresholds:**")
        st.markdown(f"- Publish Ready: {quality.get('publish_ready_threshold', 'N/A')}")
        st.markdown(f"- Min Words: {quality.get('min_word_count', 'N/A')}")
        st.markdown(f"- Entity Coverage: {quality.get('entity_coverage_threshold', 'N/A')}")

    except Exception as e:
        st.error(f"Error loading config: {e}")

# Main content area
st.header("📝 Content Input")

# Text input
content_text = st.text_area(
    "Enter content to analyze",
    height=300,
    placeholder="Paste your content here...\n\nExample for e-commerce:\n'This Nike Air Max sneaker features a breathable mesh upper, cushioned midsole, and durable rubber outsole. Available in sizes 7-13. Price: $129.99. Free shipping on orders over $50. 30-day return policy.'",
    help="Enter the content you want to analyze for quality and completeness"
)

# Analyze button
analyze_button = st.button("🚀 Analyze Content", type="primary", use_container_width=True)

# Analysis section
if analyze_button:
    if not content_text.strip():
        st.warning("⚠️ Please enter some content to analyze")
    elif not api_key:
        st.warning("⚠️ Please enter your OpenAI API key in the sidebar")
    else:
        try:
            with st.spinner("Analyzing content..."):
                # Load config
                config = DomainConfig.load(config_path)

                # Initialize client with API key
                client = EmbeddingClient(api_key=api_key)

                # Get content embedding
                content_embedding = client.get_embedding(content_text)

                # Initialize analyzer (without pre-generating all embeddings for speed)
                # We'll generate them on-demand
                st.info("🔄 Generating reference embeddings... (this may take a minute on first run)")

                analyzer = ContentAnalyzer(config)
                analyzer.client = client

                # Generate embeddings for this domain
                with st.spinner("Generating entity embeddings..."):
                    entities = config.get_entities()
                    analyzer._entity_embeddings = {}
                    for category, entity_list in entities.items():
                        results = client.get_embeddings_batch(entity_list, show_progress=False)
                        analyzer._entity_embeddings[category] = {
                            entity: result.embedding
                            for entity, result in zip(entity_list, results)
                        }

                with st.spinner("Generating topic embeddings..."):
                    topics = config.get_topics()
                    all_topics = [t for topic_list in topics.values() for t in topic_list]
                    if all_topics:
                        topic_results = client.get_embeddings_batch(all_topics, show_progress=False)
                        analyzer._topic_embeddings = {
                            topic: result.embedding
                            for topic, result in zip(all_topics, topic_results)
                        }
                    else:
                        analyzer._topic_embeddings = {}

                with st.spinner("Generating question embeddings..."):
                    questions = config.get_questions()
                    if questions:
                        question_results = client.get_embeddings_batch(questions, show_progress=False)
                        analyzer._question_embeddings = {
                            q: result.embedding
                            for q, result in zip(questions, question_results)
                        }
                    else:
                        analyzer._question_embeddings = {}

                # Run analyses
                st.success("✅ Analysis complete!")

                # Display results
                st.header("📊 Analysis Results")

                # Create tabs for different analyses
                tab1, tab2, tab3, tab4 = st.tabs([
                    "Entity Coverage",
                    "Topic Completeness",
                    "Answer Density",
                    "Citation Readiness"
                ])

                # Entity Coverage
                with tab1:
                    entity_result = analyzer.analyze_entity_coverage(content_embedding)

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Overall Coverage", f"{entity_result.overall_coverage:.1%}")
                    with col2:
                        st.metric("Entities Present", len(entity_result.present_entities))
                    with col3:
                        st.metric("Entities Missing", len(entity_result.missing_entities))

                    st.subheader("Coverage by Category")
                    for category, score in entity_result.entity_coverage.items():
                        st.progress(score, text=f"{category}: {score:.1%}")

                    if entity_result.present_entities:
                        with st.expander("✅ Present Entities"):
                            for entity in entity_result.present_entities[:10]:
                                st.markdown(f"- {entity}")
                            if len(entity_result.present_entities) > 10:
                                st.markdown(f"*...and {len(entity_result.present_entities) - 10} more*")

                    if entity_result.entity_suggestions:
                        with st.expander("💡 Suggestions"):
                            for suggestion in entity_result.entity_suggestions:
                                st.info(suggestion)

                # Topic Completeness
                with tab2:
                    completeness_result = analyzer.assess_completeness(content_embedding)

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Completeness Score", f"{completeness_result.completeness_score:.1%}")
                    with col2:
                        st.metric("Topics Covered", len(completeness_result.covered_topics))
                    with col3:
                        st.metric("Topics Missing", len(completeness_result.missing_topics))

                    if completeness_result.covered_topics:
                        with st.expander("✅ Covered Topics"):
                            for topic in completeness_result.covered_topics[:10]:
                                st.markdown(f"- {topic}")
                            if len(completeness_result.covered_topics) > 10:
                                st.markdown(f"*...and {len(completeness_result.covered_topics) - 10} more*")

                    if completeness_result.missing_topics:
                        with st.expander("❌ Missing Topics"):
                            for topic in completeness_result.missing_topics[:10]:
                                st.markdown(f"- {topic}")
                            if len(completeness_result.missing_topics) > 10:
                                st.markdown(f"*...and {len(completeness_result.missing_topics) - 10} more*")

                    if completeness_result.recommendations:
                        st.subheader("💡 Recommendations")
                        for rec in completeness_result.recommendations:
                            st.info(rec)

                # Answer Density
                with tab3:
                    answer_result = analyzer.analyze_answer_density(content_embedding, content_text)

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Answer Density", f"{answer_result.answer_density_score:.1%}")
                    with col2:
                        st.metric("Questions Answered", len(answer_result.questions_answered))
                    with col3:
                        st.metric("Questions Missed", len(answer_result.questions_unanswered))

                    if answer_result.questions_answered:
                        with st.expander("✅ Questions Answered"):
                            for q in answer_result.questions_answered[:10]:
                                st.markdown(f"- {q}")
                            if len(answer_result.questions_answered) > 10:
                                st.markdown(f"*...and {len(answer_result.questions_answered) - 10} more*")

                    if answer_result.questions_unanswered:
                        with st.expander("❌ Questions Not Answered"):
                            for q in answer_result.questions_unanswered[:10]:
                                st.markdown(f"- {q}")
                            if len(answer_result.questions_unanswered) > 10:
                                st.markdown(f"*...and {len(answer_result.questions_unanswered) - 10} more*")

                    if answer_result.answerable_sections:
                        st.subheader("📝 Answerable Sections")
                        for section in answer_result.answerable_sections[:3]:
                            with st.expander(f"{section['section_type'].replace('_', ' ').title()} (score: {section['quote_score']:.2f})"):
                                st.markdown(section['preview'])

                    if answer_result.improvement_suggestions:
                        st.subheader("💡 Suggestions")
                        for suggestion in answer_result.improvement_suggestions:
                            st.info(suggestion)

                # Citation Readiness
                with tab4:
                    citation_result = analyzer.analyze_citation_readiness(content_embedding, content_text)

                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Citation Potential", f"{citation_result.total_citation_potential:.1%}")
                    with col2:
                        st.metric("Citation Opportunities", len(citation_result.opportunities))

                    if citation_result.opportunities:
                        st.subheader("📌 Citation-Worthy Sections")
                        for i, opp in enumerate(citation_result.opportunities[:5], 1):
                            with st.expander(f"Opportunity #{i} (score: {opp.citation_score:.2f})"):
                                st.markdown(f"**Reason:** {opp.reason}")
                                st.markdown(f"**Content:**")
                                st.markdown(f"> {opp.section_text}")
                                st.markdown(f"**Suggestion:** {opp.suggested_format}")

                # Overall quality score
                st.divider()
                st.header("🎯 Overall Quality Score")

                quality = analyzer.get_quality_score(
                    entity_result,
                    completeness_result,
                    answer_result,
                    citation_result
                )

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Overall Score", f"{quality['overall_score']:.1%}")
                with col2:
                    publish_status = "✅ Ready" if quality['is_publish_ready'] else "⚠️ Needs Work"
                    st.metric("Publish Ready", publish_status)
                with col3:
                    st.metric("Threshold", f"{quality['publish_threshold']:.1%}")

                # Component breakdown
                st.subheader("Score Breakdown")
                for component, score in quality['component_scores'].items():
                    st.progress(score, text=f"{component.replace('_', ' ').title()}: {score:.1%}")

                # API usage stats
                st.divider()
                stats = client.get_usage_stats()
                with st.expander("📈 API Usage Stats"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("API Calls", stats['api_calls'])
                    with col2:
                        st.metric("Cache Hits", stats['cache_hits'])
                    with col3:
                        st.metric("Estimated Cost", f"${stats['estimated_cost']:.4f}")

        except Exception as e:
            st.error(f"❌ Error during analysis: {str(e)}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p><strong>Domain-Agnostic Content Analyzer</strong></p>
    <p>Powered by OpenAI Embeddings • PostgreSQL pgvector • Python • Streamlit</p>
</div>
""", unsafe_allow_html=True)
