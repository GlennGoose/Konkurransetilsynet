# Market monitor

* Automated market surveillance and competition analysis application.

## 🔍 Data exploration and quality audit 🔍

Before developing the analysis logic and pipeline modules, all input
files in "input" were systematically inspected for missing values,
key consistency, formatting anomalies, and boundary edge cases.

## 🗝️ Key architectural decisions and data handling rules 🔒

1. ### Dual entity architecture (est_id vs. orgnr)

Physical establishments est_id define spatial boundaries and geographic catchment
radiuses. 
Legal enterprises (orgnr) anchor financial accounts and public contract wins.

2. ### Proportional revenue allocation and fallback imputation

Enterprise revenue from 'accounts.csv' is distributed across subsidiary establishment
locations proportionally based on establishment employee headcounts. For entities missing
from 'accounts.csv', establishment revenue is found using: 

* Imputed Revenue = Establishment Employees * Industry Median Revenue per Employee

3. ### Corporate group consolidation threshold > 50% equity

In compliance with competition law standards, a subsidiary is consolidated under a parent
(group_id) if and only if the parent holds strictly > 50% equity shareholding
(share_pct > 50.0). Minority stakes like 35% leave the subsidiary as an independent entity.

4. ### Drive-time catchment radius via centrality index

Geographic market boundaries around municipalities scale dynamically based on
'centrality.csv' scores:
* Urban (Centrality 800–1000): 10-15 minutes drive-time radius. 
* Semi-Urban (Centrality 600–799): 20 minutes drive-time radius. 
* Medium Rural (Centrality 300–599): 30 minutes drive-time radius. 
* Rural (Centrality < 300): 45 minutes drive-time radius

## 🎯 Questions and data requirements 🎯

The application pipeline is designed around answering these 4 core analytical questions:

1. ### Market concentration (HHI) and acquisition impact

* Q - Did local market concentration (HHI) increase significantly in a specific municipality or catchment area following an acquisition or ownership shift?

Data needed:
- 'establishments.csv' (est_id, orgnr, municipality_no, lat, lon , employees)
- 'accounts.csv' (revenue) | # per year
- 'ownership.csv' (share_pct) | # > 50% to aggregate subsidiaries under parent group_id
- 'centrality.csv' (centrality_index) | # to define local market geographic radius

2. ### structural market dynamics

* Q - Which structural market events (Entry, exit, or ownership change) occurred between consecutive years within target civil engineering sub-sectors?

Data needed:

Multiyear records
- 'establishments.csv' (year, est_id) | # tracking for site level presence
- 'units.csv' (year, orgnr) | # tracking for legal enterprise presence

Multiyear extractions
- 'ownership.csv' | # detecting parent group control changes between years

3. ### Public procurement dominance

* Q - Is public procurement contract value within a municipality dominated by a single corporate group across specific CPV product categories over time?

Data needed:
- 'tenders.csv' (winner_orgnr, value_nok, cpv, municipality_no, year) | Show us if a group is capturing a disproportionate share of public sector contract value in a local market over time
- 'ownership.csv'  (owner_orgnr, owned orgnr)| # If (owner_orgnr) owns 60% of (owned_orgnr) we trace up the chain to find the top-level parent entity

4. ### Data completeness and imputation impact

* Q - What percentage of active establishments lack direct financial statements, and how significantly does revenue imputation affect calculated local market shares compared to reported accounts?

Data needed:
- 'establishments.csv' (employees, nace, orgnr) cross-referenced against 'accounts.csv' (revenue)

### ❓ Why add 'ground_truth.csv' ❓

* Description:
Generated test data containing planted market events to evaluate model detection accuracy. 

* Contents:
Planted target events (expected = 1 or 2):
Valid concentration shifts, such as corporate takeovers and public tender captures 1.

* Decoy / distractor events (expected = 0):
Non-qualifying events, such as minority equity acquisitions (such as 35% stake) or
spread-out procurement tenders, designed to test against false positives.

* Pipeline Purpose:
Serves as the ground truth for evaluation.py, which counts how many planted events are found and how many decoys are wrongly flagged.

## Results on real data

The analysis gave 31 flags. The three planted events were all found, and none of the four decoys were flagged.

| Year | Market | Flag | Real or false | Why |
|---|---|---|---|---|
| 2023–2025 | National (42.99) | High concentration | False | Q-STAR Energy is a staffing agency registered under NACE 42.990 in Brreg. Its revenue makes it look like the largest company (30 %), which inflates HHI. NACE codes are self-reported and not always correct. |