"""Company groups from ownership.csv: who controls whom."""
import config


def controller_map(links, year):
    """Direct controlling owner of each company this year: {owned_orgnr: owner_orgnr}.

    Only stakes above CONTROL_THRESHOLD_PCT count as control.
    """
    parent = {}
    for link in links:
        if str(link["year"]) == str(year) and float(link["share_pct"]) > config.CONTROL_THRESHOLD_PCT:
            parent[link["owned_orgnr"]] = link["owner_orgnr"]
    return parent


def group_map(links, year, orgnrs):
    """Top owner (group) of each company, found by following the chain upwards.

    A company without a controlling owner is its own group.
    """
    parent = controller_map(links, year)
    groups = {}
    for orgnr in orgnrs:
        top = orgnr
        seen = {orgnr}
        # Stop if we come back to a company we have already visited (a cycle)
        while top in parent and parent[top] not in seen:
            top = parent[top]
            seen.add(top)
        groups[orgnr] = top
    return groups