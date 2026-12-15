# Atomic Settlement, Netting, and Market Liquidity — Replication Code

This repository contains the Python code and configuration for Chapter 4 of
*Atomic Settlement, Netting, and Market Liquidity: A Theoretical Analysis of
Liquidity Provision Under Alternative Settlement Regimes* by Malaika Pohl Khader.

## Reproduce the results

Run these commands from the repository root. The supplied configuration was
tested with Python 3.12.16, NumPy 2.3.5 and Matplotlib 3.10.8.

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

On Windows PowerShell, use `py -m venv .venv` and then run
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and
`.\.venv\Scripts\python.exe run.py`.

Open `outputs/results_overview.html` in a browser. `results.csv` retains
unrounded scenario results, and `thresholds.csv` lists the analytical
breakpoints. Figures are saved as PNG and vector PDF files. Use
`python run.py --no-plots` to generate the tables and the text-only report.

The baseline uses `H = 75`, `L_D = 0` and `alpha_A = 0.5`. It should
produce these rounded results:

| Settlement regime | Volume | Full quoted spread (bp) | Effective participant cost (bp) |
| --- | ---: | ---: | ---: |
| Deferred net | 100.00 | 5.000 | 2.608 |
| Immediate atomic | 88.55 | 4.752 | 2.807 |

The run reports one skipped reference-preserving demand calibration. At a
slope multiplier of 0.5, the reference targets would require a nonpositive
position-cost parameter.

## Parameters and interpretation


`parameters.json` contains separate MM and participant netting, Danish/European rate and tariff proxies, and the reference targets. B is derived from reference elasticity; A and gamma are derived once at load time. Atomic netting is zero. Netting sweeps vary one agent at a time; all other demand parameters stay fixed.

Cash: annual 1.60% Nationalbank reference effective 6 June 2025; not the observed investor funding rate. Securities: annual 1.50% Clearstream DKK end-of-day tariff effective 1 July 2026; not an observed intraday charge or market-wide average. One effective day is an assumption. MM cash cost zero abstracts from collateral and balance-sheet costs. Reference spread 5 bp is rounded from Nasdaq May 2026 Danske Bank RTWAS (4.862 bp). Common deferred netting 0.75 is an assumed rounded European CCP-value scenario, not an agent estimate. Reference elasticity magnitude is 1.5.

H and L_D are exogenous normalised availability scenarios. The capacity formula applies to the specified delivery-pressure sequence, not arbitrary daily turnover. Gross deliveries are not peak funding stocks.

Participant-buffer scenarios set participant netting to zero consistently with Chapter 3 participant extension and retain the calibrated demand parameters. Their deferred volume need not be 100. Costs and principal buffers are separate components; aggregate requirements and unnetted buffer needs must not be added.

B sensitivity has two versions: fixed A/gamma and alternative recalibrations preserving the reference. A recalibration requiring nonpositive gamma is skipped and reported. Risk savings are illustrative, split equally between agents; the report uses the combined threshold implied by the two agent-specific netting rates.

`securities_low_cost` uses the historical D’Avolio 17 bp annual fee with demand parameters fixed. The cost-incidence sweep reallocates a fixed sum of raw resource costs between the market maker and participants. With the supplied common deferred netting rates, total effective resource cost also remains fixed. This second property need not hold with asymmetric deferred netting.

## Files

- `model.py` calibrates the model and solves for equilibrium.
- `run.py` runs the scenarios and builds figures.
- `thresholds.py` computes continuous sensitivity analyses and thresholds.
- `reporting.py` generates the HTML report and summary tables.
- `outputs/input_config.json` and `outputs/resolved_parameters.json` record the run inputs and calibrated model parameters.

The output records coverage, critical securities access, capacity volume shortfall, effective-cost and spread wedges, securities shadow value, and the unconstrained marginal-cost benchmark. With participant constraints, the total shortfall is relative to the common unconstrained optimum; mm_capacity_shortfall instead ignores participant caps. The shadow value is the right derivative for extra MM access and is zero at a tie with a fixed participant cap.

Alternative elasticity calibrations use 1.25, 1.5 and 2.0. Demand-slope multiplier sweeps are separate fixed-intercept experiments. The additional-access scenario now retains reference MM netting (0.75), with H=10.

## Continuous threshold analysis

Run `python run.py` to regenerate all figures and CSVs. The original benchmark
uses an atomic peak delivery share of 0.5. Set `alpha_A` in the configuration
to change that share. Deferred peak deliveries retain the original sequence.
Atomic gross deliveries remain V/2 even when the peak initial requirement is
lower because receipts become available between deliveries.

- **netting_thresholds** maps both deferred netting rates. The left panel shows
  the proportional reduction in atomic resource costs needed to match deferred unconstrained volume.
  The right panel shows the full-spread difference under profit maximisation at unchanged resource
  prices, with equal-spread lines for both pricing rules. Capacity is slack
  for these analytical comparisons.
- **sequence_thresholds** compares continuous initial access curves at fixed
  proportional sequences. One, two and four equal sell–buy blocks correspond
  to peak shares of 0.5, 0.25 and 0.125. Black dots mark equal positive-trade
  quotes for the configured atomic sequence.
- **risk_thresholds** shows the deferred risk-cost saving needed to exceed
  realised deferred volume at given atomic capacity. Zero residual atomic
  risk and equal incidence of deferred risk cost are assumed.
- **advance_access** treats H=25 as a given buffer and lets the dealer buy
  extra securities reservation at a constant illustrative fee, separately
  from per-trade mobilisation costs. This assumes the reserved securities
  are available before delivery and that there is no upper reservation limit.
- **participant_buffer_thresholds** marks where cash stops raising realised
  volume given securities holdings and the dealer's own capacity.
- **elasticity_thresholds** varies elasticity while preserving the deferred
  reference targets. The left boundary is the lower limit for positive gamma.

`thresholds.csv` lists the analytical breakpoints. The detailed grids retain
full precision. Values and price proxies are illustrative. The spread gap is
atomic minus deferred, and all spread figures use full quoted spreads.
The palette uses the UCPH design guide's red (#901A1E) and grey (#666666).
