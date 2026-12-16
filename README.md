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
spread-out procurement tenders, designed to test against false positives 1, 2. 

* Pipeline Purpose:
Serves as the ground-truth baseline for "evaluation.py" to compute precision, recall, 
and detection accuracy 2.

# Assumptions and other decisions

## Market
We chose civil engineering and construction ("anleggsvirksomhet"), NACE codes 42.11 (construction of roads and motorways) and 42.99 (other civil engineering). We chose it for two reasons:

1. **Sample size.** The national market has about 480 firms. That is small enough to check flags by hand and to rerun the analysis many times in the sensitivity tests, but large enough to give real variation between municipalities. The model is built to work on larger markets and datasets too, with some adjustments to the settings.
2. **Variation.** The industry differs a lot between municipalities in number of firms, number of employees and revenue. This lets us test how the model behaves in very different markets and how strong the results are.

The model is a screening tool. It doesn't prove that competition is harmed, but it points to markets that need a closer look, such as a sharp rise in concentration.

## Data
Most of our data comes from Doffin, Enhetsregisteret and Regnskapsregisteret, with only [ownership.csv] and [tenders.csv] being synthetic. 

The model uses these data:

| Data | Used for |
|---|---|
| Establishments: organisation number, NACE code, employees, municipality, latitude and longitude | Placing each business in a local market |
| Accounts: revenue per company | Calculating market shares |
| Ownership links | Merging companies into owner groups |
| Centrality score per municipality | Setting the size of the local market |
| Tenders: buyer, winner and value | Checking concentration in public procurement |

**Market shares are calculated, not collected.** We could not find a list of market shares, so we assumed that revenue represents market power. A group's market share is its revenue divided by the total revenue in the local market. Revenue is only reported per company, so we split it across the company's establishments by number of employees. Companies without accounts get their employees multiplied by the median revenue per employee. This is the most important assumption, since the HHI and all the flags are built on these shares.

**Local markets need location data.** The HHI can only be calculated once the market is defined, so we collected latitude, longitude and municipality for each establishment. The market around a municipality is every establishment within a drive-time radius, plus the municipality's own establishments (see Config / thresholds).

**Groups, not companies.** The HHI is calculated per owner group, because companies owned by the same parent are not independent competitors.

**Flags are signals.** A flag means the numbers pass a screening rule, not that something is wrong.

## Config / thresholds

All thresholds are set in `config.py`. They are judgement calls, so we tested them with `sensitivity.py`.

| Setting | Value | What it does |
|---|---|---|
| Detour factor | 1.3 | Roads are about 30% longer than the straight line, so straight-line distance is multiplied by 1.3 |
| Drive speed | 55 km/h | Average speed used to turn distance into drive time |
| Catchment radius | [values from CATCHMENT_MINUTES] min, 45 min fallback | Defines the local market around a municipality, based on its centrality score. Less central municipalities fall back to 45 minutes |
| Missing centrality | 500 | Default score if a municipality has no centrality data |
| Control threshold | [CONTROL_THRESHOLD_PCT]% | A stake above this counts as control, and the owner's group includes the company |
| Min. establishments | [MIN_ESTABLISHMENTS] | Markets with fewer establishments are skipped, since the HHI says little about competition |
| Screening rules | [SCREEN_RULES] | A local market is flagged if the HHI level and the HHI increase both pass a rule |
| Dominance | [DOMINANCE_SHARE]% share, [DOMINANCE_LEAD] points lead, [DOMINANCE_YEARS] years | One group must hold this share and lead over number two for this many years in a row |
| Tenders | min. [TENDER_MIN_COUNT] tenders, HHI rise of [TENDER_DELTA_HHI] | A buyer municipality is flagged if tender HHI rises by this much |
| Severity | HHI rise capped at 800, HHI level capped at 4 000 | Used only to rank flags from 0 to 1 |

### Sensitivity
We reran the analysis with detour factor 1.1 to 1.6, speed 45 to 70 km/h, radius ×0.5 to ×1.5 and screening increase ×0.8 to ×1.2 (81 runs). A flag that appears in at least 90% of runs is called robust, and one below 50% is called fragile.