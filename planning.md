# Planning

## Vision
A screening tool that helps case handlers at Konkurransetilsynet find local road
construction markets where competition may be getting weaker, so they know where to look first.

## User stories

### 1. Rising concentration
As a case handler, I want a ranked list of local road construction markets where
concentration has risen significantly, so that I know where to start looking.

Acceptance criteria:
- HHI is calculated for each local market and year
- A market is flagged when it meets the EU screening thresholds
- Flags are sorted by severity
- The takeover in Klepp (2024) is flagged

### 2. Persistent dominance
As a case handler, I want to see which groups have held at least 50 % of a local market
for two years or more, so that I can check whether competition is weak.

Acceptance criteria:
- Companies with an owner above 50 % are counted as one group
- A 35 % minority stake does not merge two companies
- A market is flagged when one group has at least 50 % for two years in a row

### 3. Tender concentration
As a case handler, I want to see municipalities where public road contracts are won by
fewer and fewer groups, so that I can check if competition in procurement is weak.

Acceptance criteria:
- Tender HHI is calculated per municipality and year
- Only municipalities with at least 15 tenders are checked
- Bodø (2024) is flagged, Bergen is not

## Definition of Done
- All 32 unit tests pass
- evaluation.py finds 3 of 3 planted events and flags 0 of 4 decoys
- Bad input gives a clear error message instead of a crash
- The code is reviewed and commented by another group member

## Next item in the backlog
Real ownership data. It affects every screen, so it comes first. After that, new screens
for abuse of market power and collusion in tenders, and more industries.