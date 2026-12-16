"""Company groups from ownership.csv: who controls whom."""  # Module docstring: this file turns ownership data into company groups
import config  # Your settings; CONTROL_THRESHOLD_PCT is used below


def controller_map(links, year):  # Builds a lookup from each company to its direct controlling owner
    """Direct controlling owner of each company this year: {owned_orgnr: owner_orgnr}.

    Only stakes above CONTROL_THRESHOLD_PCT count as control.
    """
    parent = {}  # Maps owned company -> its owner ("parent" in the ownership tree)
    for link in links:  # Each link is one ownership row: owner, owned company, stake %, year
        if str(link["year"]) == str(year) and float(link["share_pct"]) > config.CONTROL_THRESHOLD_PCT:  # Keep only rows from this year where the stake is large enough to count as control. str() and float() handle values read from CSV as text
            parent[link["owned_orgnr"]] = link["owner_orgnr"]  # Record who controls the owned company
    return parent


def group_map(links, year, orgnrs):  # For each company in orgnrs, finds the ultimate owner at the top of its ownership chain
    """Top owner (group) of each company, found by following the chain upwards.

    A company without a controlling owner is its own group.
    """
    parent = controller_map(links, year)  # Direct owners for this year
    groups = {}  # Result: company -> top owner
    for orgnr in orgnrs:
        top = orgnr  # Start at the company itself
        seen = {orgnr}  # Companies already visited, used to detect cycles
        # Stop if we come back to a company we have already visited (a cycle)
        while top in parent and parent[top] not in seen:  # Keep climbing while the current company has an owner that we haven't visited yet
            top = parent[top]  # Move up one level
            seen.add(top)
        groups[orgnr] = top  # The last company reached is the group. If there was no owner, it is the company itself
    return groups