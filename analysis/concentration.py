"""HHI is a concentration measures. It goes from 0 to 10 000, where 10 000 is monopoly, and for duopoly it gives 5 000"""
from typing import Dict, Iterable

def shares_from_weights(weights_by_group: Dict[str, float]) -> Dict[str, float]:
    if any(weight < 0 for weight in weights_by_group.values()):
        raise ValueError("weights cannot be negative")
    # Turns each group's revenue into a market share in %.
    total = sum(weights_by_group.values())
    if total <= 0:
        return {}
    return {group: 100.0 * weight / total for group, weight in weights_by_group.items()} # Share from weights is the revenue. So 100 * revenue / total for group that gives market share for each market in %.

def hhi(shares: Dict[str, float]) -> float:  # Adds up the squared shares to measure concentration.
    return sum(share * share for share in shares.values()) # The HHI explains the market concentration from 0 to 10 000, where monopoly is 100^2 = 10 000 and duopoly two companies is 50^2 + 50^2 = 5 000.


def concentration_ratio(shares: Dict[str, float], k: int = 3) -> float:
    if k < 1:
        raise ValueError("k must be at least 1")
    # Adds up the shares of the k largest groups (3 by default).
    return sum(sorted(shares.values(), reverse=True)[:k]) # This is combined market share between the 3 largest group, that is if the market share is for four companies (40,30,20,10) the combined between those three are 40+30+20 = 90.


def weighted_mean(values: Iterable[float], weights: Iterable[float]) -> float:  # Average where values with larger weights count more.
    values, weights = list(values), list(weights)
    total = sum(weights)
    if total <= 0:
        return sum(values) / len(values) if values else 0.0
    return sum(v * w for v, w in zip(values, weights)) / total # Here larger weight count more. If you have one HHI per municipality, that are weighted by revenue. If all weights are zero, a plain average are being used.