# Market monitor
 
A tool that monitors market concentration in Norwegian road construction (NACE 42.11 and 42.99)
for Konkurransetilsynet. It combines public data with synthetic data, and flags local markets and
public tenders where concentration is rising, so a case handler knows where to look first.
 
## How to run
 
```
pip install -r requirements.txt
python -m unittest discover -s tests -t .   # tests
python cli.py --nace 42                     # analysis in the terminal
python evaluation.py                        # check against the planted events
uvicorn main:app --reload                   # API, open http://127.0.0.1:8000/docs
streamlit run streamlit_app/app.py          # dashboard (the API must be running)
```
 
The input data is already in `input/`. To fetch it again:
 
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
 
### 4. Missing accounts
 
How many companies lack accounts, and how much does the estimated revenue affect the market shares?
 
Data: `establishments.csv`, `accounts.csv`
 
## Testing with planted events
 
`input/ground_truth.csv` lists events we planted in the synthetic data:
 
* Events that must be found (expected = 1): a takeover in Klepp, a 60 % stake in Inderøy,
  and one company winning most tenders in Bodø.
* Decoys that must not be flagged (expected = 0): a 35 % stake in Gjerdrum,
  and tenders in Bergen that stay spread out.
 
`evaluation.py` counts how many planted events are found and how many decoys are wrongly flagged.
 
Result: all three planted events found, none of the four decoys flagged.
 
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
| 2023–2025 | National (42.99) | High concentration | False | Q-STAR Energy is a staffing agency registered under NACE 42.990 in Brreg. Its revenue makes it look like the largest company (30 %), which inflates HHI. NACE codes are self-reported and not always correct. |
| [year] | [municipality] | LOCAL_CONCENTRATION_INCREASE | Real | [what changed and how it was confirmed] |
 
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

