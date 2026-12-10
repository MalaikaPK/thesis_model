"""Readable report and focused Chapter 4 figures; no extra dependencies."""
import csv
import html

KU_RED = "#901A1E"
KU_GREY = "#666666"
REGIME_STYLE = {
    "deferred": {"color": KU_GREY, "linestyle": "--"},
    "atomic": {"color": KU_RED, "linestyle": "-"},
}

LABELS = {
 'elasticity_calibration':'Reference-preserving elasticity calibrations', 'common_netting':'Common deferred netting', 'netting_profiles':'Different agent netting profiles',
 'baseline':'Baseline comparison', 'mm_netting':'Market-maker netting (participant netting fixed)', 'participant_netting':'Participant netting (market-maker netting fixed)', 'demand_recalibrated':'Alternative reference-preserving demand calibrations', 'securities_low_cost':'Historical low securities borrowing fee',
 'initial_securities':'Initial securities H', 'additional_access':'Additional access L_D (H=10, reference MM netting)',
 'resource_cost_scale':'Common resource-cost multiplier', 'demand_sensitivity':'Demand sensitivity B multiplier',
 'position_cost':'Position cost gamma multiplier', 'cost_incidence':'Market maker share of total resource costs',
 'risk':'Deferred risk cost; atomic risk cost zero', 'participant_profile':'Participant resource profiles',
 'cost_cases':'Separate resource-cost configurations', 'netting_capacity':'Netting and initial availability',
 'risk_capacity':'Risk benefit and atomic capacity', 'participant_buffers':'Separate cash and securities constraints',
 'atomic_cost_scale':'Atomic resource-cost multiplier (deferred unchanged)'}
NOTES = {
 'elasticity_calibration':'Each reference elasticity recalibrates B, A and gamma to deferred V=100 and spread=5 bp. It is not a change in B alone.',
 'common_netting':'Both deferred netting parameters change; calibrated demand and resource costs remain fixed.',
 'netting_profiles':'Illustrative profiles, not estimated agent differences; calibrated demand parameters remain fixed.',
 'baseline':'Compare volume, full spread and total effective participant cost. Narrower spread need not mean cheaper trading.',
 'cost_cases':'The same A, B and gamma are retained. Only market maker / only participant cases remove costs; they do not hold total cost fixed. Zero costs are shown with ample and scarce securities.',
 'netting_capacity':'Same H in both regimes. Gross atomic capacity uses the configured peak delivery share. Netting can affect both cost and delivery capacity.',
 'risk_capacity':'Deferred total risk cost is atomic residual risk plus the stated benefit; both are split equally between agents. Atomic can have higher actual volume only if the risk threshold and capacity condition hold.',
 'participant_buffers':'Participant netting is zero; demand parameters remain at the reference values. Cash and securities buffer limits use no cross-investor netting. More of one buffer helps only if the other buffer and MM capacity permit.',
 'atomic_cost_scale':'Changes effective atomic resource costs directly. This can represent lower effective resource-use duration; the program does not simulate reuse.',
 'demand_recalibrated':'A and gamma are recalibrated for each B to retain deferred V=100 and spread=5 bp. Invalid positive-gamma calibrations are skipped.',
 'participant_profile':'Participant netting is set to zero to match the unnetted buffer extension; A, B and gamma stay fixed.',
 'demand_sensitivity':'B is changed while A and gamma remain fixed; this is not a recalibration to the same benchmark.',
 'position_cost':'Gamma is varied with all other demand parameters fixed.'}


def report(rows,p,out,plots=True,analyses=()):
    selected = ['baseline','cost_cases','netting_capacity','risk_capacity','participant_buffers','atomic_cost_scale']
    keys = ['scenario','x','regime','volume','volume_unconstrained','full_spread_bps','participant_effective_cost_bps','mm_binds','participant_binds']
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        w.writerows({k:r[k] for k in keys} for r in rows if r['scenario'] in selected)
    sections=[]
    for scenario in LABELS:
        group=[r for r in rows if r['scenario']==scenario]
        if not group:continue
        lines=[]
        for r in group:
            binding=', '.join(n for k,n in [('mm_binds','Market maker'),('participant_binds','Participant')] if r[k]) or 'None'
            lines.append('<tr>'+''.join(f'<td>{html.escape(str(v))}</td>' for v in [r['x'],r['regime'].title(),f"{r['volume']:.2f}",f"{r['volume_unconstrained']:.2f}",f"{r['full_spread_bps']:.3f}",f"{r['participant_effective_cost_bps']:.3f}",binding])+'</tr>')
        fig=out/f'{scenario}.png'
        image=f'<img src="{fig.name}" alt="{LABELS[scenario]}">' if plots and fig.exists() else ''
        sections.append(f'<section><h2>{LABELS[scenario]}</h2><p>{NOTES.get(scenario,"Parameters other than the indicated change remain fixed.")}</p>{image}<div class="scroll"><table><thead><tr><th>Configuration / varied value</th><th>Regime</th><th>Actual volume</th><th>Unconstrained volume</th><th>Full spread (bp)</th><th>Effective cost (bp)</th><th>Binding constraint</th></tr></thead><tbody>{"".join(lines)}</tbody></table></div></section>')
    if analyses:
        images = ''.join(
            f'<h3>{title}</h3><a href="{name}.pdf"><img src="{name}.png" alt="{title}"></a>'
            for name, title in analyses
        ) if plots else ''
        sections.insert(1, '<section><h2>Continuous threshold analysis</h2>'
                        '<p><a href="thresholds.csv">Analytical thresholds (CSV)</a>. '
                        'See also <a href="alternative_profiles.csv">alternative resource profiles</a>. Detailed grids are in the accompanying CSV files.</p>' + images + '</section>')
    params=''.join(f'<li>{k}: {v:.8g}</li>' for k,v in vars(p).items())
    threshold=(p.eta_M_D*(p.r_MC+p.r_MS)+p.eta_P_D*(p.r_PC+p.r_PS))/2*10000
    doc=f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Chapter 4 results</title><style>body{{font:16px system-ui;max-width:1250px;margin:40px auto;padding:0 20px;color:#172e42;background:#f7f9fc}}section{{background:white;padding:22px;margin:24px 0;border-radius:10px}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #dde4ed}}th{{background:#edf2f8}}img{{width:100%;height:auto}}.scroll{{overflow:auto}}details{{padding:15px;background:white}}@media print{{body{{background:white}}section{{break-inside:avoid}}}}</style><h1>Chapter 4 — numerical results</h1><p>Illustrative scenarios, not empirical estimates. Start with the baseline, then inspect cost and capacity mechanisms. All spreads and per-unit costs are relative to p=1; volume is in normalised security units.</p><p><b>How to read:</b> Actual volume is constrained by demand and available resources. Unconstrained volume excludes capacity limits. Effective participant cost includes half-spread and participant resource/risk costs. “None” means no capacity is strictly below preferred volume.</p><p>Benchmark risk-benefit threshold: <b>{threshold:.4f} bp per unit traded</b>. This threshold alone does not guarantee higher actual atomic volume.</p><details><summary>Resolved parameters</summary><ul>{params}</ul></details>{''.join(sections)}<p>summary.csv provides rounded-view columns for comparison; results.csv retains full precision and components. For thesis figures use the matching PDFs. Aggregate gross/effective deliveries are not peak funding stocks.</p></html>'''
    (out/'results_overview.html').write_text(doc)


def extra_figures(rows, out):
    import matplotlib.pyplot as plt
    import textwrap

    metrics = [
        ("volume", "Actual volume"),
        ("full_spread_bps", "Full spread (bp)"),
        ("participant_effective_cost_bps", "Effective cost (bp)"),
    ]

    # Category comparisons: horizontal bars, one panel per metric.
    for scenario in [
        "cost_cases",
        "participant_profile",
        "participant_buffers",
    ]:
        group = [
            r for r in rows
            if r["scenario"] == scenario
        ]
        labels = list(dict.fromkeys(r["x"] for r in group))
        display_labels = [
            textwrap.fill(
                str(label).replace("_", " "),
                width=25,
            )
            for label in labels
        ]

        panel_height = max(3.3, 0.38 * len(labels))
        share_scenario_axis = scenario == "cost_cases"

        fig, axes = plt.subplots(
            1, 3,
            figsize=(12, panel_height),
            sharey=share_scenario_axis,
            layout="constrained",
        )

        for ax, (key, xlabel) in zip(axes, metrics):
            for i, regime in enumerate(("deferred", "atomic")):
                values = [
                    next(
                        r[key] for r in group
                        if r["x"] == label
                        and r["regime"] == regime
                    )
                    for label in labels
                ]

                positions = [
                    j + (i - 0.5) * 0.36
                    for j in range(len(labels))
                ]

                ax.barh(
                    positions,
                    values,
                    height=0.36,
                    color=REGIME_STYLE[regime]["color"],
                    hatch="//" if regime == "deferred" else None,
                    edgecolor="white",
                    label=regime.title(),
                )

            ax.set_xlabel(xlabel)
            ax.grid(axis="x", alpha=0.2)
            ax.set_axisbelow(True)

        if share_scenario_axis:
            axes[0].set_yticks(range(len(labels)), display_labels)
            axes[0].invert_yaxis()

            for ax in axes[1:]:
                ax.tick_params(axis="y", left=False, labelleft=False)
        else:
            for ax in axes:
                ax.set_yticks(range(len(labels)), display_labels)
                ax.invert_yaxis()

        axes[0].legend(
            loc="lower center",
            bbox_to_anchor=(0.5, 1.02),
            ncol=2,
            frameon=False,
        )

        fig.savefig(
            out / f"{scenario}.png",
            dpi=200,
            bbox_inches="tight",
        )
        fig.savefig(
            out / f"{scenario}.pdf",
            bbox_inches="tight",
        )
        plt.close(fig)

    # Capacity comparisons: one panel per row.
    for scenario in ["netting_capacity", "risk_capacity"]:
        group = [
            r for r in rows
            if r["scenario"] == scenario
        ]

        groups = list(dict.fromkeys(
            r["x"].rsplit("; ", 1)[0]
            for r in group
        ))

        fig, axes = plt.subplots(
            1, len(groups),
            figsize=(10, 3.3),
            squeeze=False,
            layout="constrained",
        )

        for ax, label in zip(axes[0, :], groups):
            for regime in ("deferred", "atomic"):
                subset = [
                    r for r in group
                    if r["regime"] == regime
                    and r["x"].rsplit("; ", 1)[0] == label
                ]
                subset = sorted(
                    subset,
                    key=lambda r: float(
                        r["x"].rsplit("=", 1)[1]
                    ),
                )

                xs = [
                    float(r["x"].rsplit("=", 1)[1])
                    for r in subset
                ]

                ax.plot(
                    xs,
                    [r["volume"] for r in subset],
                    marker="o",
                    markersize=4,
                    **REGIME_STYLE[regime],
                    label=regime.title(),
                )

                if regime == "atomic":
                    ax.plot(
                        xs,
                        [
                            r["volume_unconstrained"]
                            for r in subset
                        ],
                        linestyle=":",
                        color=KU_RED,
                        label="Atomic unconstrained",
                    )

            ax.set_title(label)
            ax.set_ylabel("Actual volume")
            ax.set_xlabel(
                "Netting"
                if scenario == "netting_capacity"
                else "Risk benefit (bp)"
            )
            ax.grid(alpha=0.2)

        axes[0, 0].legend(
            loc="best",
            frameon=False,
        )

        fig.savefig(
            out / f"{scenario}.png",
            dpi=200,
            bbox_inches="tight",
        )
        fig.savefig(
            out / f"{scenario}.pdf",
            bbox_inches="tight",
        )
        plt.close(fig)