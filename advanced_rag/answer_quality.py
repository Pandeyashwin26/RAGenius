"""
Answer Quality Assessment

Confidence scoring, source attribution, and fact verification.
"""
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import Counter

logger = logging.getLogger(__name__)


@dataclass
class QualityScore:
    """Quality assessment for an answer"""
    overall_score: float  # 0-1
    confidence: float  # 0-1
    completeness: float  # 0-1
    attribution_score: float  # 0-1
    verification_score: float  # 0-1
    warnings: List[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'overall_score': round(self.overall_score, 3),
            'confidence': round(self.confidence, 3),
            'completeness': round(self.completeness, 3),
            'attribution_score': round(self.attribution_score, 3),
            'verification_score': round(self.verification_score, 3),
            'warnings': self.warnings or []
        }


@dataclass
class Citation:
    """Source citation"""
    source: str
    page: Optional[int] = None
    quote: Optional[str] = None
    relevance_score: float = 1.0
    
    def format(self, style: str = "apa") -> str:
        """Format citation in specified style"""
        if style == "apa":
            citation = self.source
            if self.page:
                citation += f", p. {self.page}"
            return f"({citation})"
        elif style == "mla":
            citation = self.source
            if self.page:
                citation += f" {self.page}"
            return f"({citation})"
        else:
            return self.source


class ConfidenceScorer:
    """Calculate confidence scores for answers"""
    
    # Hedging words that indicate uncertainty
    HEDGING_WORDS = {
        'might', 'maybe', 'perhaps', 'possibly', 'probably', 'likely',
        'could', 'would', 'should', 'may', 'seems', 'appears',
        'suggests', 'indicates', 'unclear', 'uncertain', 'approximately'
    }
    
    def calculate_confidence(self, answer: str, sources: List[Dict[str, Any]],
                           retrieval_scores: Optional[List[float]] = None) -> float:
        """
        Calculate confidence score for an answer
        
        Args:
            answer: Generated answer
            sources: Source documents used
            retrieval_scores: Retrieval scores for sources
        
        Returns:
            Confidence score (0-1)
        """
        scores = []
        
        # 1. Retrieval score (how well sources match query)
        if retrieval_scores:
            avg_retrieval_score = sum(retrieval_scores) / len(retrieval_scores)
            scores.append(min(avg_retrieval_score, 1.0))
        
        # 2. Source agreement (number of sources)
        source_score = min(len(sources) / 3.0, 1.0)  # More sources = higher confidence
        scores.append(source_score)
        
        # 3. Answer length (too short might indicate lack of info)
        length_score = min(len(answer.split()) / 50.0, 1.0)  # Target ~50 words
        scores.append(length_score)
        
        # 4. Hedging detection (reduce confidence if uncertain language)
        hedging_penalty = self._detect_hedging(answer)
        hedging_score = 1.0 - hedging_penalty
        scores.append(hedging_score)
        
        # 5. Completeness (check if answer addresses question)
        completeness = self._check_completeness(answer)
        scores.append(completeness)
        
        # Calculate weighted average
        confidence = sum(scores) / len(scores)
        
        logger.debug(f"Confidence scores: retrieval={scores[0] if retrieval_scores else 'N/A'}, "
                    f"sources={source_score:.2f}, length={length_score:.2f}, "
                    f"hedging={hedging_score:.2f}, completeness={completeness:.2f}")
        
        return confidence
    
    def _detect_hedging(self, text: str) -> float:
        """
        Detect hedging language
        
        Returns:
            Penalty factor (0-1, higher = more hedging)
        """
        words = text.lower().split()
        hedging_count = sum(1 for word in words if word in self.HEDGING_WORDS)
        
        # Penalize based on hedging density
        if len(words) == 0:
            return 0.0
        
        hedging_density = hedging_count / len(words)
        penalty = min(hedging_density * 5, 0.5)  # Max 50% penalty
        
        return penalty
    
    def _check_completeness(self, answer: str) -> float:
        """
        Check if answer seems complete
        
        Returns:
            Completeness score (0-1)
        """
        # Check for incomplete indicators
        incomplete_indicators = [
            r'\.{3}$',  # Ends with ...
            r'etc\.$',  # Ends with etc.
            r'and so on$',
            r'among others$'
        ]
        
        for pattern in incomplete_indicators:
            if re.search(pattern, answer.strip()):
                return 0.7  # Reduced score for incomplete answer
        
        # Check for complete sentence
        if not answer.strip().endswith(('.', '!', '?')):
            return 0.8
        
        return 1.0


class SourceAttributor:
    """Attribute answer segments to source documents"""
    
    def __init__(self, similarity_threshold: float = 0.7):
        """
        Initialize source attributor
        
        Args:
            similarity_threshold: Threshold for matching
        """
        self.similarity_threshold = similarity_threshold
    
    def attribute_sources(self, answer: str, sources: List[Dict[str, Any]],
                         embed_function=None) -> List[Citation]:
        """
        Attribute answer to sources
        
        Args:
            answer: Generated answer
            sources: Source documents
            embed_function: Optional embedding function for semantic matching
        
        Returns:
            List of citations
        """
        citations = []
        
        # Split answer into sentences
        sentences = self._split_sentences(answer)
        
        for source in sources:
            source_content = source.get('content', '')
            source_name = source.get('source', 'Unknown')
            source_page = source.get('page')
            
            # Find matching quotes
            matches = []
            for sentence in sentences:
                # Check for direct quotes
                if self._is_quote_in_source(sentence, source_content):
                    matches.append(sentence)
                # Check for paraphrasing (if embed function available)
                elif embed_function and self._is_paraphrase(sentence, source_content, embed_function):
                    matches.append(sentence)
            
            if matches:
                # Create citation with best quote
                best_quote = max(matches, key=len)
                relevance = len(matches) / len(sentences) if sentences else 0
                
                citation = Citation(
                    source=source_name,
                    page=source_page,
                    quote=best_quote[:100],  # Truncate long quotes
                    relevance_score=relevance
                )
                citations.append(citation)
        
        # Sort by relevance
        citations.sort(key=lambda c: c.relevance_score, reverse=True)
        
        return citations
    
    def generate_citations(self, citations: List[Citation], style: str = "apa") -> str:
        """
        Generate formatted citations
        
        Args:
            citations: List of citations
            style: Citation style (apa, mla, etc.)
        
        Returns:
            Formatted citation string
        """
        if not citations:
            return ""
        
        formatted = [c.format(style) for c in citations]
        return ", ".join(formatted)
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        sentences = re.split(r'[.!?]+\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _is_quote_in_source(self, quote: str, source: str) -> bool:
        """Check if quote appears in source"""
        # Normalize for comparison
        quote_norm = ' '.join(quote.lower().split())
        source_norm = ' '.join(source.lower().split())
        
        # Check for exact match or high overlap
        if quote_norm in source_norm:
            return True
        
        # Check for substantial word overlap
        quote_words = set(quote_norm.split())
        source_words = set(source_norm.split())
        
        if len(quote_words) == 0:
            return False
        
        overlap = len(quote_words & source_words) / len(quote_words)
        return overlap > self.similarity_threshold
    
    def _is_paraphrase(self, sentence: str, source: str, embed_function) -> bool:
        """Check if sentence is paraphrase of source content"""
        try:
            # Get embeddings
            sent_embedding = embed_function(sentence)
            source_embedding = embed_function(source[:500])  # Use first part of source
            
            # Calculate similarity
            similarity = self._cosine_similarity(sent_embedding, source_embedding)
            
            return similarity > self.similarity_threshold
        except:
            return False
    
    def _cosine_similarity(self, vec1, vec2) -> float:
        """Calculate cosine similarity"""
        try:
            import numpy as np
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except:
            return 0.0


class FactVerifier:
    """Verify facts against source documents"""
    
    def __init__(self, strict_mode: bool = False):
        """
        Initialize fact verifier
        
        Args:
            strict_mode: Use strict verification rules
        """
        self.strict_mode = strict_mode
    
    def verify_answer(self, answer: str, sources: List[Dict[str, Any]],
                     embed_function=None) -> Dict[str, Any]:
        """
        Verify answer against sources
        
        Args:
            answer: Generated answer
            sources: Source documents
            embed_function: Optional embedding function
        
        Returns:
            Verification results
        """
        # Extract claims from answer
        claims = self._extract_claims(answer)
        
        # Verify each claim
        verified_claims = []
        unverified_claims = []
        
        for claim in claims:
            is_verified = self._verify_claim(claim, sources, embed_function)
            
            if is_verified:
                verified_claims.append(claim)
            else:
                unverified_claims.append(claim)
        
        # Calculate verification score
        total_claims = len(claims)
        if total_claims == 0:
            verification_score = 1.0
        else:
            verification_score = len(verified_claims) / total_claims
        
        # Detect potential hallucinations
        hallucinations = self._detect_hallucinations(answer, sources)
        
        return {
            'verification_score': verification_score,
            'verified_claims': verified_claims,
            'unverified_claims': unverified_claims,
            'hallucinations': hallucinations,
            'total_claims': total_claims
        }
    
    def _extract_claims(self, text: str) -> List[str]:
        """Extract factual claims from text"""
        # Split into sentences
        sentences = re.split(r'[.!?]+\s+', text)
        
        claims = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                # Filter out questions and opinions
                if not sentence.endswith('?') and not self._is_opinion(sentence):
                    claims.append(sentence)
        
        return claims
    
    def _is_opinion(self, sentence: str) -> bool:
        """Check if sentence is an opinion rather than fact"""
        opinion_indicators = [
            'i think', 'i believe', 'in my opinion', 'it seems',
            'i feel', 'personally', 'arguably', 'debatable'
        ]
        
        sentence_lower = sentence.lower()
        return any(indicator in sentence_lower for indicator in opinion_indicators)
    
    def _verify_claim(self, claim: str, sources: List[Dict[str, Any]],
                     embed_function=None) -> bool:
        """Verify a single claim against sources"""
        # Check each source
        for source in sources:
            content = source.get('content', '')
            
            # Check for direct mention
            if self._claim_in_source(claim, content):
                return True
            
            # Check semantic similarity if embed function available
            if embed_function:
                try:
                    claim_embedding = embed_function(claim)
                    source_embedding = embed_function(content[:1000])
                    
                    similarity = self._cosine_similarity(claim_embedding, source_embedding)
                    
                    if similarity > 0.8:  # High similarity threshold
                        return True
                except:
                    pass
        
        return False
    
    def _claim_in_source(self, claim: str, source: str) -> bool:
        """Check if claim appears in source"""
        # Normalize
        claim_norm = ' '.join(claim.lower().split())
        source_norm = ' '.join(source.lower().split())
        
        # Extract key terms from claim
        claim_words = set(claim_norm.split())
        source_words = set(source_norm.split())
        
        # Remove common words
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'is', 'are'}
        claim_words -= common_words
        
        if len(claim_words) == 0:
            return False
        
        # Check overlap
        overlap = len(claim_words & source_words) / len(claim_words)
        
        # Strict mode requires higher overlap
        threshold = 0.8 if self.strict_mode else 0.6
        return overlap >= threshold
    
    def _detect_hallucinations(self, answer: str, sources: List[Dict[str, Any]]) -> List[str]:
        """Detect potential hallucinations"""
        hallucinations = []
        
        # Check for specific numbers/dates that might be made up
        numbers = re.findall(r'\b\d+(?:\.\d+)?%?\b', answer)
        dates = re.findall(r'\b\d{4}\b', answer)
        
        # Combine sources
        combined_sources = ' '.join(s.get('content', '') for s in sources)
        
        # Check if numbers appear in sources
        for num in numbers:
            if num not in combined_sources:
                hallucinations.append(f"Unverified number: {num}")
        
        # Check if dates appear in sources
        for date in dates:
            if date not in combined_sources:
                hallucinations.append(f"Unverified date: {date}")
        
        return hallucinations
    
    def _cosine_similarity(self, vec1, vec2) -> float:
        """Calculate cosine similarity"""
        try:
            import numpy as np
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except:
            return 0.0


class AnswerQualityAssessor:
    """Comprehensive answer quality assessment"""
    
    def __init__(self, embed_function=None, strict_mode: bool = False):
        """
        Initialize quality assessor
        
        Args:
            embed_function: Optional embedding function
            strict_mode: Use strict verification
        """
        self.confidence_scorer = ConfidenceScorer()
        self.source_attributor = SourceAttributor()
        self.fact_verifier = FactVerifier(strict_mode=strict_mode)
        self.embed_function = embed_function
    
    def assess_answer(self, answer: str, sources: List[Dict[str, Any]],
                     retrieval_scores: Optional[List[float]] = None) -> QualityScore:
        """
        Perform comprehensive quality assessment
        
        Args:
            answer: Generated answer
            sources: Source documents
            retrieval_scores: Optional retrieval scores
        
        Returns:
            Quality score with all metrics
        """
        # Calculate confidence
        confidence = self.confidence_scorer.calculate_confidence(
            answer, sources, retrieval_scores
        )
        
        # Verify facts
        verification = self.fact_verifier.verify_answer(
            answer, sources, self.embed_function
        )
        
        # Attribute sources
        citations = self.source_attributor.attribute_sources(
            answer, sources, self.embed_function
        )
        
        # Calculate attribution score
        if len(sources) > 0:
            attribution_score = len(citations) / len(sources)
        else:
            attribution_score = 0.0
        
        # Calculate completeness
        completeness = self.confidence_scorer._check_completeness(answer)
        
        # Generate warnings
        warnings = []
        if confidence < 0.5:
            warnings.append("Low confidence score")
        if verification['verification_score'] < 0.7:
            warnings.append("Some claims could not be verified")
        if verification['hallucinations']:
            warnings.extend(verification['hallucinations'])
        if attribution_score < 0.5:
            warnings.append("Weak source attribution")
        
        # Calculate overall score
        overall_score = (
            confidence * 0.3 +
            verification['verification_score'] * 0.3 +
            attribution_score * 0.2 +
            completeness * 0.2
        )
        
        return QualityScore(
            overall_score=overall_score,
            confidence=confidence,
            completeness=completeness,
            attribution_score=attribution_score,
            verification_score=verification['verification_score'],
            warnings=warnings
        )


def assess_answer_quality(answer: str, sources: List[Dict[str, Any]],
                         retrieval_scores: Optional[List[float]] = None,
                         embed_function=None) -> Dict[str, Any]:
    """
    Convenience function for answer quality assessment
    
    Args:
        answer: Generated answer
        sources: Source documents
        retrieval_scores: Optional retrieval scores
        embed_function: Optional embedding function
    
    Returns:
        Quality assessment results
    """
    assessor = AnswerQualityAssessor(embed_function=embed_function)
    quality_score = assessor.assess_answer(answer, sources, retrieval_scores)
    return quality_score.to_dict()
