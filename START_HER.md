# Kontinuerte tærskler til specialet

Åbn `outputs/results_overview.html` for figurer og resultater. PDF-figurerne kan indsættes direkte i Overleaf. De eksisterende scenarier er med i pakken sammen med de nye analyser.

Kør beregningerne igen fra mappen med `run.py`.

    python -m pip install -r requirements.txt
    python run.py

## Placering i specialet

- **§3.5.** Definér den maksimale kumulerede nettoudlevering som andel af volumen, alpha_A. Ved fast sekvens og proportionale handelsblokke er den nødvendige startbeholdning alpha_A gange volumen. Kapaciteten er H/alpha_A for positiv alpha_A. Ved alpha_A=0 giver denne sekvens ingen securities-kapacitetsgrænse. Gross obligations kan stadig være V/2.
- **§4.3.** Brug sequence_thresholds.pdf. Figuren viser kontinuerte H-kurver for alternative leveringssekvenser. Det sorte punkt viser samme quoted spread for den konfigurerede atomiske sekvens. Se thresholds.csv for alle beregnede krydspunkter.
- **§4.4 og §4.6.** Brug netting_thresholds.pdf. Venstre panel viser den nødvendige atomiske ressourcebesparelse ved forskellige nettinggrader. Højre panel viser quoted spread ved faste ressourcepriser og grænsen for lige spread under begge prisregler.
- **§4.4.3 og appendiks.** Brug elasticity_thresholds.pdf og alternative_profiles.csv til at skelne mellem genkalibrering og ændrede ressourceomkostninger ved faste efterspørgselsparametre.
- **§4.5.** Brug risk_thresholds.pdf og participant_buffer_thresholds.pdf til at vise grænserne for højere realiseret volumen og bindende deltagerressourcer.
- **Valgfri modeludvidelse.** Brug advance_access.pdf til at vise optimal forhåndsadgang ved en særskilt reservationspris. Den antagne pris dækker forhåndsreservation, mens det eksisterende ressourceled dækker mobilisering pr. handel. Læs README.md for antagelserne.

Titlen og problemformuleringen beholdes. Figurernes priser angives som fulde quoted spreads. Der er ingen LaTeX-kilde i pakken.
