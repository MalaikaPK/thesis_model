# Atomic settlement model — Python 3.12 / macOS

Dette er et nyt selvstændigt projekt, ikke en ændring af din eksisterende model.py.

## Start i VS Code
Åbn denne mappe. Kør i terminalen:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python run.py

Vælg derefter .venv som Python interpreter i VS Code.
CSV og figurer (PNG/PDF) ligger i outputs. Uden matplotlib:

    python run.py --no-plots

## Ændr parametre
Redigér parameters.json. resource mode direct_bps er effektiv omkostning pr.
ressourceenhed i basispoint; det er IKKE en årlig rente.
Alternativt kan fx r_PC erstattes med:

    {"mode": "annual", "annual_percent": 4.9, "effective_days": 1, "day_basis": 360}

Dette er en valgfri omkostningsproxy. effective_days måler antaget prissat
ressourcebrug, ikke automatisk settlement delay. Modellen følger ikke genbrug
eller peak funding. Direkte omkostninger kan også repræsentere gebyrer/services.

Demand mode reference beregner A og gamma EN GANG før scenarierne fra B,
reference_volume og reference_full_spread_bps. Ændrer du inputfilen og kører igen,
rekalibreres referencebenchmark. For helt faste efterspørgselsparametre brug:

    {"mode": "direct", "A": 301.12666666666667, "B": 800000,
     "gamma": 0.000001249527777777778}

Scenarier ændrer IKKE A og gamma automatisk. B- og gamma-sweeps er separate
ændringer med øvrige parametre faste, ikke alternativer der alle matcher samme
referencepunkt. p=1 er obligatorisk i denne version. Volumen/H/L er normaliserede
enheder, ikke bp. Du må ikke ændre enheder for B uden at ændre alle øvrige priser.

## Filer og output
model.py: kostomregning, benchmark og ligevægt.
run.py: scenarier, CSV og grafer.
parameters.json: input, labels og participant-profiler.
outputs/resolved_parameters.json: de faktisk anvendte A/B/gamma/r.
outputs/input_config.json: kopi af input til reproduktion.
outputs/results.csv: ønsket/faktisk volumen, spreads, costs, constraints og profit.

additional_access-scenariet bruger eksplicit H=10 og eta_D=0.5, så L_D kan binde.
risk-scenariet fordeler deferred risk cost ligeligt mellem M og P, atomic risk=0.
participant-profiler bruger samme efterspørgsel. Individuelle buffers bruger ingen
nettingfaktor; CSV's aggregate participant requirements er baseline-aggregater,
ikke de individuelle køberes/sælgeres bufferkrav. Kapacitetsgrænserne gælder den
specificerede delivery-pressure-sekvens, ikke vilkårlig daglig omsætning.

Ved nul handel vises en choke quote; den er ikke en observeret transaktionspris.
Ved participant-capacity vises spreadet der får ønsket volumen til at matche cap.
Det er en market-clearing quote-konvention, ikke en model af pro-rata rationering.

## Kilder og status
Benchmark er illustrativt og blander historiske referencepunkter:
DTCC (2022): nettingmotivation, ikke estimat af begge ressourcers single-security eta.
Fed (2023): collateralised intraday overdraft fee, ikke gratis cash for alle dealers.
Fed (18 Sep 2024): IORB 4.9%, ikke participants observerede lånerente.
D'Avolio (2002): general collateral aktielånsfee 17 bp årligt, ikke obligationer.
Spread 5 bp, B, H og L er scenarieantagelser. A/gamma er afledte.

https://www.dtcc.com/dtcc-connection/articles/2022/june/07/clash-or-convergence-can-traditional-and-digital-assets-settlement-coexist
https://www.federalreserve.gov/paymentsystems/files/psr_guide.pdf
https://www.federalreserve.gov/newsevents/pressreleases/monetary20240918a1.htm
https://doi.org/10.1016/S0304-405X(02)00206-4

Python 3.12 understøttes; ingen platformsspecifik kode. Opret en ny mappe/repository
i GitHub Desktop, eller tilføj filerne til dit eksisterende repo uden at overskrive
anden kode. .gitignore udelader virtual environment og genererede outputs.
