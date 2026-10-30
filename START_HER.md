# Opdateret kapitel 4 og Python

Dette er en ny arbejdskopi. De uploadede originaler er ikke erstattet.

## Overleaf

Mappen thesis indeholder hele projektet med:
- omskrevet sections/results.tex (kapitel 4);
- opdateret sections/appendix.tex;
- genberegnede figurer;
- seks nye referencer i bibliography.bib, også samlet separat i new_references.bib;
- nye referencetal i abstract, introduktion og konklusion;
- sections/market_layers_perspective.tex: valgfri perspektivering til diskussionskapitlet. Filen er ikke tilføjet til main.tex.

Opret gerne et separat Overleaf-projekt fra indholdet af thesis, så versionerne er lette at sammenligne. Ellers erstat de nævnte filer og figures-mappen i en kopi af dit eksisterende projekt. Kapitel 2 og 3 er ikke redigeret.

## Python

Kør fra python-mappen:

    python -m pip install -r requirements.txt
    python run.py

Åbn outputs/results_overview.html. outputs/results.csv indeholder alle resultater med fuld præcision. Brug PDF-figurerne i specialet.

Reference: eta_M,D=eta_P,D=0.75, referenceelasticitet=1.5, deferred volumen=100, spread=5 bp. Effektive resource-cost proxies er uændrede. B beregnes nu fra referenceelasticiteten; A og gamma kalibreres derefter. Referenceparametrene fastholdes i almindelige scenarier. Elasticitetskalibreringer med 1.25 og 2.0 er separate forsøg.

Beregnet atomic referencevolumen: 88.55405; spread: 4.75213 bp; effektiv participant cost: 2.80662 bp. Tallene er scenarieresultater, ikke empiriske effektestimater.

Nye felter: critical_securities_access, mm_coverage, participant_coverage, capacity_volume_shortfall, mm_capacity_shortfall, capacity_effective_cost_wedge_bps, capacity_spread_wedge_bps, securities_shadow_value, mc_volume_unconstrained og mc_full_spread_unconstrained_bps. Marginal-cost-benchmarket er ukonstraintet og bruger samme demandparametre uden genkalibrering. Under participant constraints er den samlede shortfall ikke nødvendigvis forårsaget af MM alene. Shadow value rapporterer højreafledningen ved mere MM-access; den er nul, hvis en uændret participant-cap er mindst lige så stram.

## Kontrol

Python er kørt med figurgenerering. Referencemål og elasticitet er kontrolleret. Ti kapacitetstilfælde er sammenholdt med en uafhængig bounded numerical profit optimisation og finite-difference-kontrol af shadow value. Citation keys og kildekodens krydshenvisninger er kontrolleret.

Kapitel 4 er syntax-kompileret separat med forenklet præambel og citation placeholders. Ingen overfull-box-fejl blev rapporteret. Fuld specialekompilering og færdig bibliography-layout kunne ikke kontrolleres lokalt: biblatex-chicago og biber findes ikke her. Compile derfor den komplette version i Overleaf og kontrollér bibliografi, sidetal og figurplacering. Der leveres ikke en færdigkompileret specialepdf.

## Fortolkning

Netting 0.75 og elasticitet 1.5 er litteraturmotiverede valg; kilderne estimerer ikke modellens specifikke agentparametre. En dags ressourcebrug og identiske omkostningsplaner på tværs af regimer er antagelser. Kildekontrollen af de nye referencer er beskrevet i samtalen. Nasdaq-spreadobservationen er bevaret fra dit udkast og ikke genkontrolleret i denne koderevision.
