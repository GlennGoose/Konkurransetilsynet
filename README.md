# AnomalyFinderz
 
A tool that monitors market concentration in Norwegian road construction (NACE 42.11 and 42.99)
for Konkurransetilsynet. It combines public data with synthetic data, and flags local markets and
public tenders where concentration is rising, so a case handler knows where to look first.
 
## How to run

Tested with Python 3.14. The packages in `requirements.txt` need Python 3.11 or newer.

**1. Set up a virtual environment** (once, in the project folder):

```
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

In PyCharm, choose the interpreter `.venv` under "No interpreter" in the bottom right corner
and let it install the packages.

**2. Run the project.** If the play button doesn't work, open the terminal (View > Tool Windows >
Terminal, or Ctrl+´) and paste the commands one at a time:

```
python -m unittest discover -s tests -t .   # tests
python cli.py --nace 42                     # analysis in the terminal
python evaluation.py                        # check against the planted events
python -m analysis.sensitivity              # how robust the flags are (about 7 seconds)
uvicorn main:app --reload                   # API, open http://127.0.0.1:8000/docs
streamlit run streamlit_app/app.py          # dashboard, in a separate terminal (the API must be running)
```

## What is delivered and how to check it

| User story | Flag | How to check |
|---|---|---|
| 1. Rising concentration | LOCAL_CONCENTRATION_INCREASE | `python evaluation.py` finds Klepp 2024 and Inderøy 2025 |
| 2. Persistent dominance | PERSISTENT_DOMINANCE | Klepp 2025 in the dashboard: one group with 100 % for two years |
| 3. Concentrated tenders | TENDER_CONCENTRATION_INCREASE | Bodø 2024 in the dashboard and in `python evaluation.py` |

 

 
```
python data/fetch_brreg.py
python data/fetch_accounts.py
python data/synthetic.py
```
 
## Project structure
 
| Folder / file | What it does |
|---|---|
| `data/` | Fetches real data from Brreg and Regnskapsregisteret, makes the synthetic data, and reads the CSV files |
| `model/entities.py` | One small class for each type of input data |
| `analysis/` | HHI, local markets, ownership groups, tender concentration and flags |
| `services/market_service.py` | Runs the analysis once and keeps the result for the API |
| `routers/` | The API endpoints |
| `streamlit_app/app.py` | The dashboard |
| `evaluation.py` | Compares the flags with the planted events in `input/ground_truth.csv` |
| `config.py` | All thresholds and settings in one place |
 
## Data
 
| File | Source |
|---|---|
| `establishments.csv`, `units.csv` | Enhetsregisteret (Brreg), with coordinates from Kartverket |
| `accounts.csv` | Regnskapsregisteret (company accounts only, not group accounts) |
| `centrality.csv` | SSB centrality index 2023 |
| `tenders.csv` | Doffin, plus synthetic tenders (ids starting with `SYN-`) |
| `ownership.csv` | Synthetic, since there is no open data on ownership |
| `ground_truth.csv` | The answer key for the planted events |
 
Only companies with at least 15 employees are included, and municipal companies and other
public bodies are removed. Tunnel construction (42.13) is left out.
 
Before writing the analysis, we checked the input files for missing values, duplicate rows
and municipality numbers that had lost their leading zero.
 
## Key decisions
 
### 1. Establishments and companies
 
An establishment (`est_id`) is a physical location, and decides which local market it belongs to.
A company (`orgnr`) has the accounts and wins the tenders.
 
### 2. Revenue per establishment
 
A company's revenue is split across its establishments by number of employees.
Companies without accounts get an estimate:
 
* Estimated revenue = employees × median revenue per employee in the industry
 
### 3. Ownership groups above 50 %
 
A company is counted as part of its owner's group only if the owner has more than 50 %.
A minority stake, like 35 %, leaves the company as an independent competitor.
 
### 4. Local markets by drive time
 
Each municipality's market reaches a certain drive time, based on the SSB centrality index:
 
* Centrality 800 or more: 10 minutes
* Centrality 600–799: 20 minutes
* Centrality 300–599: 30 minutes
* Centrality below 300: 45 minutes
 
A municipality's own establishments are always part of its market.
 
### 5. When something is flagged
 
Based on the EU merger guidelines, a local market is flagged when
HHI is at least 2000 and rose by at least 150, or HHI is at least 1000 and rose by at least 250.
A market needs at least 2 establishments.
For tenders, a municipality needs at least 15 tenders in a year, and HHI must rise by at least 800. 
A market is also flagged as persistent dominance when one group has at least 50 % of the revenue,
is at least 20 percentage points ahead of number two, and this lasts for at least 2 years in a row.
 
## Questions the tool answers
 
### 1. Market concentration after acquisitions
 
Did local concentration (HHI) rise in a municipality after an acquisition or change of owner?
 
Data: `establishments.csv`, `accounts.csv`, `ownership.csv`, `centrality.csv`
 
### 2. Structural changes
 
Which companies changed owner group between two years?
 
Data: `ownership.csv`, `units.csv`
 
### 3. Public tenders
 
Is the value of public road contracts in a municipality won by one group more and more over time?
 
Data: `tenders.csv`, `ownership.csv`

 
## Testing with planted events
 
`input/ground_truth.csv` lists events we planted in the synthetic data:
 
* Events that must be found (expected = 1): a takeover in Klepp, a 60 % stake in Inderøy,
  and one company winning most tenders in Bodø.
* Decoys that must not be flagged (expected = 0): a 35 % stake in Gjerdrum,
  and tenders in Bergen that stay spread out.
 
`evaluation.py` counts how many planted events are found and how many decoys are wrongly flagged.
 
Result: all three planted events found, none of the four checks flagged.
 
## Results on real data
 
The analysis gave 96 flags: 65 persistent dominance, 30 local concentration increases and 1 tender flag.

Most dominance flags are in small rural markets where only one or two companies are left after
the filter of 15 employees. Smaller local competitors are not in the data, so dominance there is
probably overstated. The 30 local increases come mostly from changes in revenue, since the
establishments are the same every year. Only the planted takeovers are real ownership changes.
The only tender flag is the planted one in Bodø, because the real Doffin tenders have no value or winner. 

Two of them are examples we looked into:
 
| Year | Market | Flag | Real or false | Why |
|---|---|---|---|---|
| 2025 | Nittedal | PERSISTENT_DOMINANCE | Likely false | One group holds more than 50 % of revenue, but only a few companies pass the 15-employee filter, so smaller competitors are missing from the data. The flag is fragile in the sensitivity analysis. |
| 2024 | Klepp | LOCAL_CONCENTRATION_INCREASE | Real | Local HHI rose from 5 173 to 10 000. A synthetic takeover of Harveland Asfaltering merged the last two companies in the market into one group, which is the planted event in `ground_truth.csv`. The flag was confirmed by `evaluation.py` and by the ownership change shown under Events. |
 
## Limitations and reflection
 
- Brreg only shows today's establishments, so the same locations are used for 2023–2025.
  Changes between years come from revenue and ownership, not from real entries or exits.
- Revenue is for the whole company. Large firms like Skanska and NCC also do building work,
  so their share of the road market is too high.
- Drive time is estimated from straight-line distance (55 km/h plus 30 % detour), not real roads.
- About 12 % of the establishments only have a position from their postcode, so a few may end up
  in the wrong local market.
- Ownership and tender values are synthetic, because there is no open data on them.
  The real Doffin tenders have no contract value or winner.
- NACE codes are self-reported. Q-STAR Energy, a staffing agency, is registered as civil engineering.
- A minimum of 3 establishments per market hid a merger from two companies to one in Klepp.
  We lowered it to 2, since that is the most serious kind of case.

# Assumptions and other decisions


## Market
We chose civil engineering and construction ("anleggsvirksomhet"), NACE codes 42.11 (construction of roads and motorways) and 42.99 (other civil engineering). We chose it for two reasons:


1. **Sample size.** The national market has about 480 firms. That is small enough to check flags by hand and to rerun the analysis many times in the sensitivity tests, but large enough to give real variation between municipalities. The model is built to work on larger markets and datasets too, with some adjustments to the settings.
2. **Variation.** The industry differs a lot between municipalities in number of firms, number of employees and revenue. This lets us test how the model behaves in very different markets and how strong the results are.


The model is a screening tool. It doesn't prove that competition is harmed, but it points to markets that need a closer look, such as a sharp rise in concentration.


## Data
Most of our data comes from Doffin, Enhetsregisteret and Regnskapsregisteret, with only [ownership.csv] being fully synthetic and [tenders.csv] being partially synthetic.

Between 3 and 5 of the 75 companies lack accounts each year (5 in 2023, 3 in 2024 and 3 in 2025).
Their revenue is estimated from the number of employees, and it makes up only 0.8–1.2 % of the total.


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
| Catchment radius | 10/20/30/45 min, 45 min fallback | Defines the local market around a municipality, based on its centrality score. Less central municipalities fall back to 45 minutes |
| Missing centrality | 500 | Default score if a municipality has no centrality data |
| Control threshold | 50% | A stake above this counts as control, and the owner's group includes the company |
| Min. establishments | 2 | Markets with fewer establishments are skipped, since the HHI says little about competition |
| Screening rules | (2000,150) and (1000,250)| A local market is flagged if the HHI level and the HHI increase both pass a rule |
| Dominance | 50% share, 20 points lead, 2 years | One group must hold this share and lead over number two for this many years in a row |
| Tenders | min. 15 tenders, HHI rise of 800 | A buyer municipality is flagged if tender HHI rises by this much |
| Severity | HHI rise capped at 800, HHI level capped at 4 000 | Used only to rank flags from 0 to 1 |


### Sensitivity
We reran the analysis with detour factor 1.1 to 1.6, speed 45 to 70 km/h, radius ×0.5 to ×1.5 and screening increase ×0.8 to ×1.2 (81 runs). A flag that appears in at least 90% of runs is called robust, and one below 50% is called fragile.


