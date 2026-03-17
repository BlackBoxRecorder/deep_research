"""Source credibility scoring tool."""

from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlparse

from ..models.schemas import ContentItem, SourceScore

# Domain reputation tiers
tier_1_domains = {
    # Academic
    "arxiv.org",
    "pubmed.ncbi.nlm.nih.gov",
    "ncbi.nlm.nih.gov",
    "scholar.google.com",
    "jstor.org",
    "ieee.org",
    "acm.org",
    "springer.com",
    "nature.com",
    "science.org",
    "cell.com",
    # Government
    "gov",
    "whitehouse.gov",
    "congress.gov",
    "sec.gov",
    "fda.gov",
    "cdc.gov",
    "who.int",
    "un.org",
    # News - established
    "reuters.com",
    "apnews.com",
    "bloomberg.com",
    "ft.com",
    "wsj.com",
    "nytimes.com",
    "washingtonpost.com",
    "economist.com",
    "bbc.com",
    "bbc.co.uk",
    "npr.org",
    "pbs.org",
    # Tech - established
    "github.com",
    "stackoverflow.com",
    "docs.python.org",
    "developer.mozilla.org",
    "w3.org",
    "ietf.org",
    # Encyclopedia
    "wikipedia.org",
}

tier_2_domains = {
    # Major news
    "cnn.com",
    "foxnews.com",
    "usatoday.com",
    "latimes.com",
    "theguardian.com",
    "aljazeera.com",
    "dw.com",
    # Tech news
    "techcrunch.com",
    "theverge.com",
    "wired.com",
    "arstechnica.com",
    "engadget.com",
    "gizmodo.com",
    "zdnet.com",
    "cnet.com",
    # Business
    "forbes.com",
    "inc.com",
    "fastcompany.com",
    "venturebeat.com",
    # Science popular
    "scientificamerican.com",
    "newscientist.com",
    "discovery.com",
    # Education
    "edu",
    "mit.edu",
    "stanford.edu",
    "harvard.edu",
    "berkeley.edu",
    "cmu.edu",
    "caltech.edu",
    "ox.ac.uk",
    "cam.ac.uk",
}

tier_3_domains = {
    # Blogs and aggregators
    "medium.com",
    "dev.to",
    "hashnode.com",
    "substack.com",
    "blogspot.com",
    "wordpress.com",
    "tumblr.com",
    # Social
    "twitter.com",
    "x.com",
    "linkedin.com",
    "facebook.com",
    "reddit.com",
    "quora.com",
    # Video
    "youtube.com",
    "vimeo.com",
    # Other
    "wikihow.com",
    "slideshare.net",
}

# Low credibility indicators
low_credibility_indicators = {
    "fake",
    "conspiracy",
    "clickbait",
    "sponsored",
    "promoted",
}


def get_domain_reputation(domain: str) -> tuple[int, str]:
    """Get domain reputation tier and reasoning.

    Args:
        domain: The domain to check

    Returns:
        Tuple of (base_score, reasoning)
    """
    domain_lower = domain.lower()

    # Check Tier 1
    for t1 in tier_1_domains:
        if t1 in domain_lower or domain_lower.endswith(t1):
            return 90, f"Tier 1 domain: {t1}"

    # Check Tier 2
    for t2 in tier_2_domains:
        if t2 in domain_lower or domain_lower.endswith(t2):
            return 75, f"Tier 2 domain: {t2}"

    # Check Tier 3
    for t3 in tier_3_domains:
        if t3 in domain_lower or domain_lower.endswith(t3):
            return 50, f"Tier 3 domain: {t3}"

    # Unknown domain
    return 40, "Unknown domain, unverified source"


def check_content_quality(content: ContentItem) -> dict[str, float]:
    """Check content quality metrics.

    Args:
        content: The content item to evaluate

    Returns:
        Dictionary of quality factors
    """
    factors: dict[str, float] = {}
    text = content.content.lower()

    # Length factor (optimal: 1000-5000 words)
    word_count = len(text.split())
    if 500 <= word_count <= 10000:
        factors["length"] = 1.0
    elif word_count < 100:
        factors["length"] = 0.3
    elif word_count < 500:
        factors["length"] = 0.6
    else:
        factors["length"] = 0.8

    # Citations/references presence
    citation_indicators = ["[1]", "[2]", "reference", "citation", "source:", "according to"]
    citation_count = sum(1 for ind in citation_indicators if ind in text)
    factors["citations"] = min(citation_count / 3, 1.0)

    # Author information
    author = content.metadata.get("author")
    factors["author_info"] = 1.0 if author else 0.5

    # Date information
    date = content.metadata.get("date")
    factors["date_info"] = 1.0 if date else 0.5

    # Check for low credibility indicators
    low_cred_count = sum(1 for ind in low_credibility_indicators if ind in text[:1000])
    factors["credibility_indicators"] = max(0.0, 1.0 - low_cred_count * 0.2)

    return factors


def score_source(content: ContentItem | None, url: str) -> SourceScore:
    """Calculate credibility score for a source.

    Args:
        content: The parsed content (optional)
        url: The source URL

    Returns:
        SourceScore with overall score and breakdown
    """
    # Parse domain
    parsed = urlparse(str(url))
    domain = parsed.netloc.replace("www.", "")

    # Get domain reputation
    base_score, domain_reasoning = get_domain_reputation(domain)

    factors: dict[str, float] = {
        "domain_reputation": base_score / 100,
    }

    if content:
        # Content quality factors
        quality_factors = check_content_quality(content)
        factors.update(quality_factors)

        # Recency factor
        date_str = content.metadata.get("date")
        if date_str:
            try:
                # Try to parse date
                date = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                age = datetime.utcnow() - date.replace(tzinfo=None)
                if age < timedelta(days=30):
                    factors["recency"] = 1.0
                elif age < timedelta(days=365):
                    factors["recency"] = 0.8
                elif age < timedelta(days=365 * 3):
                    factors["recency"] = 0.6
                else:
                    factors["recency"] = 0.4
            except Exception:
                factors["recency"] = 0.5
        else:
            factors["recency"] = 0.5
    else:
        # No content available
        factors["content_available"] = 0.0

    # Calculate weighted score
    weights = {
        "domain_reputation": 0.3,
        "length": 0.15,
        "citations": 0.15,
        "author_info": 0.1,
        "date_info": 0.1,
        "recency": 0.1,
        "credibility_indicators": 0.1,
    }

    total_weight = 0
    weighted_sum = 0

    for factor, weight in weights.items():
        if factor in factors:
            weighted_sum += factors[factor] * weight
            total_weight += weight

    # Normalize if some factors are missing
    if total_weight > 0:
        final_score = int((weighted_sum / total_weight) * 100)
    else:
        final_score = base_score

    # Clamp to valid range
    final_score = max(0, min(100, final_score))

    # Build reasoning
    reasoning_parts = [domain_reasoning]
    if content:
        word_count = len(content.content.split())
        reasoning_parts.append(f"Content length: {word_count} words")
        if factors.get("citations", 0) > 0.5:
            reasoning_parts.append("Contains citations")
        if content.metadata.get("author"):
            reasoning_parts.append(f"Author: {content.metadata['author']}")
    else:
        reasoning_parts.append("Content not accessible")

    return SourceScore(
        url=url,
        score=final_score,
        factors=factors,
        reasoning="; ".join(reasoning_parts),
    )
