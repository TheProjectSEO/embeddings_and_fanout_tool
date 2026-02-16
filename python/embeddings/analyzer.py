"""
Content analyzer factory for domain-specific analysis.

Orchestrates all content analysis modules using configuration-driven
entity taxonomies, topics, questions, and patterns.
"""

from typing import Optional, Dict, List
from .config import DomainConfig
from .client import EmbeddingClient
from .models import ContentEmbedding
from .analysis.entities import analyze_entity_coverage, EntityCoverageResult
from .analysis.completeness import assess_completeness, CompletenessResult
from .analysis.answer_density import analyze_answer_density, AnswerDensityResult
from .analysis.citations import analyze_citation_readiness, CitationResult


class ContentAnalyzer:
    """Factory for domain-specific content analysis"""

    def __init__(self, config: Optional[DomainConfig] = None):
        """
        Initialize content analyzer with domain configuration.

        Args:
            config: DomainConfig instance. If None, loads default config.
        """
        self.config = config or DomainConfig.get_default()
        self.client = EmbeddingClient()

        # Pre-computed embeddings
        self._entity_embeddings: Optional[Dict[str, Dict[str, List[float]]]] = None
        self._topic_embeddings: Optional[Dict[str, List[float]]] = None
        self._question_embeddings: Optional[Dict[str, List[float]]] = None

    def initialize(self, show_progress: bool = True) -> None:
        """
        Generate all reference embeddings from configuration.

        This method pre-generates embeddings for all entities, topics, and
        questions defined in the domain config. Call this once before
        performing analysis to avoid regenerating embeddings each time.

        Args:
            show_progress: Whether to show progress bars during generation
        """
        print(f"Initializing analyzer for domain: {self.config.get_display_name()}")

        # Generate entity embeddings
        entities = self.config.get_entities()
        self._entity_embeddings = {}

        for category, entity_list in entities.items():
            print(f"  Generating embeddings for {len(entity_list)} {category}...")
            results = self.client.get_embeddings_batch(
                entity_list,
                show_progress=show_progress
            )
            self._entity_embeddings[category] = {
                entity: result.embedding
                for entity, result in zip(entity_list, results)
            }

        # Generate topic embeddings
        topics = self.config.get_topics()
        all_topics = []
        for topic_list in topics.values():
            all_topics.extend(topic_list)

        if all_topics:
            print(f"  Generating embeddings for {len(all_topics)} topics...")
            topic_results = self.client.get_embeddings_batch(
                all_topics,
                show_progress=show_progress
            )
            self._topic_embeddings = {
                topic: result.embedding
                for topic, result in zip(all_topics, topic_results)
            }
        else:
            self._topic_embeddings = {}

        # Generate question embeddings
        questions = self.config.get_questions()
        if questions:
            print(f"  Generating embeddings for {len(questions)} questions...")
            question_results = self.client.get_embeddings_batch(
                questions,
                show_progress=show_progress
            )
            self._question_embeddings = {
                q: result.embedding
                for q, result in zip(questions, question_results)
            }
        else:
            self._question_embeddings = {}

        print("Initialization complete!")

    def _ensure_initialized(self):
        """Raise error if analyzer hasn't been initialized."""
        if self._entity_embeddings is None:
            raise RuntimeError(
                "Analyzer not initialized. Call initialize() before running analyses."
            )

    def analyze_entity_coverage(
        self,
        content_embedding: ContentEmbedding,
        coverage_threshold: float = 0.45
    ) -> EntityCoverageResult:
        """
        Analyze entity coverage using config's entity taxonomy.

        Args:
            content_embedding: Content to analyze
            coverage_threshold: Minimum similarity to consider entity covered

        Returns:
            EntityCoverageResult with coverage analysis
        """
        self._ensure_initialized()
        return analyze_entity_coverage(
            content_embedding,
            self._entity_embeddings,
            coverage_threshold
        )

    def assess_completeness(
        self,
        content_embedding: ContentEmbedding,
        similarity_threshold: float = 0.4
    ) -> CompletenessResult:
        """
        Assess content completeness using config's topic taxonomy.

        Args:
            content_embedding: Content to analyze
            similarity_threshold: Minimum similarity to consider topic covered

        Returns:
            CompletenessResult with completeness analysis
        """
        self._ensure_initialized()
        return assess_completeness(
            content_embedding,
            self._topic_embeddings,
            similarity_threshold
        )

    def analyze_answer_density(
        self,
        content_embedding: ContentEmbedding,
        content_text: str,
        answer_threshold: float = 0.5
    ) -> AnswerDensityResult:
        """
        Analyze how well content answers common questions.

        Args:
            content_embedding: Content to analyze
            content_text: Full text content for section analysis
            answer_threshold: Minimum similarity to consider question answered

        Returns:
            AnswerDensityResult with answer analysis
        """
        self._ensure_initialized()
        return analyze_answer_density(
            content_embedding,
            self._question_embeddings,
            content_text,
            answer_threshold
        )

    def analyze_citation_readiness(
        self,
        content_embedding: ContentEmbedding,
        content_text: str
    ) -> CitationResult:
        """
        Analyze content for citation-worthy sections.

        Uses domain-specific citation patterns from config.

        Args:
            content_embedding: Content to analyze
            content_text: Full text content

        Returns:
            CitationResult with citation opportunities
        """
        # Citation analysis uses patterns from config
        # Pass config to citation analyzer
        from .analysis.citations import analyze_citation_readiness_with_config

        return analyze_citation_readiness_with_config(
            content_embedding,
            content_text,
            self.config.get_citation_patterns()
        )

    def analyze_all(
        self,
        content_embedding: ContentEmbedding,
        content_text: str,
        coverage_threshold: float = 0.45,
        completeness_threshold: float = 0.4,
        answer_threshold: float = 0.5
    ) -> Dict[str, any]:
        """
        Run all analyses on content.

        Args:
            content_embedding: Content to analyze
            content_text: Full text content
            coverage_threshold: Entity coverage threshold
            completeness_threshold: Topic completeness threshold
            answer_threshold: Answer density threshold

        Returns:
            Dictionary with all analysis results
        """
        self._ensure_initialized()

        return {
            "entity_coverage": self.analyze_entity_coverage(
                content_embedding,
                coverage_threshold
            ),
            "completeness": self.assess_completeness(
                content_embedding,
                completeness_threshold
            ),
            "answer_density": self.analyze_answer_density(
                content_embedding,
                content_text,
                answer_threshold
            ),
            "citation_readiness": self.analyze_citation_readiness(
                content_embedding,
                content_text
            ),
            "domain_info": {
                "name": self.config.get_domain_name(),
                "display_name": self.config.get_display_name(),
                "version": self.config.get_version()
            }
        }

    def get_quality_score(
        self,
        entity_coverage: EntityCoverageResult,
        completeness: CompletenessResult,
        answer_density: AnswerDensityResult,
        citation_readiness: CitationResult
    ) -> Dict[str, any]:
        """
        Calculate overall quality score based on config thresholds.

        Args:
            entity_coverage: Entity coverage result
            completeness: Completeness result
            answer_density: Answer density result
            citation_readiness: Citation readiness result

        Returns:
            Dictionary with quality assessment
        """
        thresholds = self.config.get_quality_thresholds()

        # Calculate weighted score
        scores = {
            "entity_coverage": entity_coverage.overall_coverage,
            "completeness": completeness.completeness_score,
            "answer_density": answer_density.answer_density_score,
            "citation_potential": citation_readiness.total_citation_potential
        }

        # Average all scores
        overall_score = sum(scores.values()) / len(scores)

        # Check against publish threshold
        publish_threshold = thresholds.get('publish_ready_threshold', 0.6)
        is_publish_ready = overall_score >= publish_threshold

        return {
            "overall_score": round(overall_score, 4),
            "component_scores": scores,
            "is_publish_ready": is_publish_ready,
            "publish_threshold": publish_threshold,
            "domain": self.config.get_domain_name()
        }
