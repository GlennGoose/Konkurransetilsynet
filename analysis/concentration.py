"""HHI is a concentration measures. It goes from 0 to 10 000, where 10 000 is monopoly, and for duopoly it gives 5 000"""
from typing import Dict, Iterable

def shares_from_weights(weights_by_group: Dict[str, float]) -> Dict[str, float]:
    total = sum(weights_by_group.values())
    if total <= 0:
        return {}
    return {group: 100.0 * weight / total for group, weight in weights_by_group.items()} # Share from weights is the revenue. So 100 * revenue / total for group that gives market share in %.

def hhi(shares: Dict[str, float]) -> float:
    return sum(share * share for share in shares.values()) # The HHI explains the market concentration from 0 to 10 000, where 10 000 is total monopoly.


def concentration_ratio(shares: Dict[str, float], k: int = 3) -> float:
    return sum(sorted(shares.values(), reverse=True)[:k])


def weighted_mean(values: Iterable[float], weights: Iterable[float]) -> float:
    values, weights = list(values), list(weights)
    total = sum(weights)
    if total <= 0:
        return sum(values) / len(values) if values else 0.0
    return sum(v * w for v, w in zip(values, weights)) / total
