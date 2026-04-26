"""Helpers for topic routing and compact topic metadata."""

from typing import Dict, List, TypedDict, Tuple

from .config import settings


class TopicRoutingDecision(TypedDict):
    topics: List[str]
    primary_topic: str
    top_confidence: float
    routing_topic: str
    route_candidates: List[str]
    topic_summary: str


def _sorted_topic_scores(probabilities: Dict[str, float]) -> List[Tuple[str, float]]:
    return sorted(probabilities.items(), key=lambda item: item[1], reverse=True)


def _normalize_profile(profile: str) -> str:
    value = profile.strip().lower()
    if value in {"focused", "balanced", "broad"}:
        return value
    return "balanced"


def build_topic_routing_decision(probabilities: Dict[str, float]) -> TopicRoutingDecision:
    """Build topic payload metadata used for output routing and debugability."""
    sorted_scores = _sorted_topic_scores(probabilities)

    if not sorted_scores:
        return {
            "topics": [],
            "primary_topic": "unknown",
            "top_confidence": 0.0,
            "routing_topic": "unknown",
            "route_candidates": [],
            "topic_summary": "no-topics",
        }

    primary_topic, top_confidence = sorted_scores[0]
    min_confidence = max(0.0, min(1.0, settings.TOPIC_MIN_ROUTE_CONFIDENCE))
    max_topics = max(1, settings.TOPIC_MAX_PUBLISHED_TOPICS)

    route_candidates = [
        label for label, score in sorted_scores if score >= min_confidence
    ][:max_topics]

    if primary_topic not in route_candidates:
        if len(route_candidates) >= max_topics:
            route_candidates = [primary_topic] + route_candidates[:-1]
        else:
            route_candidates = [primary_topic] + route_candidates

    profile = _normalize_profile(settings.TOPIC_ROUTING_PROFILE)
    if profile == "focused":
        topics = [primary_topic]
        routing_topic = primary_topic
    elif profile == "broad":
        topics = route_candidates
        routing_topic = primary_topic
    else:  # balanced
        topics = route_candidates
        routing_topic = route_candidates[0] if route_candidates else primary_topic

    topic_summary = (
        f"profile={profile};primary={primary_topic};"
        f"candidates={len(route_candidates)};threshold={min_confidence:.2f}"
    )

    return {
        "topics": topics,
        "primary_topic": primary_topic,
        "top_confidence": top_confidence,
        "routing_topic": routing_topic,
        "route_candidates": route_candidates,
        "topic_summary": topic_summary,
    }
