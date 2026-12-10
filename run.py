"""Run from VS Code terminal: python run.py (all paths relative to this file)."""
import argparse
import csv
import json
from dataclasses import asdict, replace
from pathlib import Path
from model import load_parameters, solve
from reporting import REGIME_STYLE
from thresholds import analyse


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=root/'parameters.json')
    parser.add_argument('--no-plots', action='store_true')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    p = load_parameters(config)
    out = root/'outputs'
    out.mkdir(exist_ok=True)
    (out/'resolved_parameters.json').write_text(json.dumps(asdict(p),indent=2))
    (out/'input_config.json').write_text(json.dumps(config,indent=2))
    rows = []
    def add(scenario,x,params,atomic_params=None,risks=None,**kwargs):
        for regime in ('deferred','atomic'):
            options = dict(kwargs)
            if scenario == 'risk':
                options = dict(risk_M_bps=x/2,risk_P_bps=x/2) if regime == 'deferred' else {}
            if risks is not None:
                options.update(risks[regime])
            used = atomic_params if regime == 'atomic' and atomic_params is not None else params
            rows.append(dict(scenario=scenario,x=x,**solve(used,regime,**options)))
    add('baseline',0,p)
    for x in config['sweeps']['eta_M_D']: add('mm_netting',x,replace(p,eta_M_D=x))
    for x in config['sweeps']['eta_P_D']: add('participant_netting',x,replace(p,eta_P_D=x))
    for x in config['sweeps']['H']: add('initial_securities',x,replace(p,H=x))
    access_case = replace(p, H=10)
    access_kink = max(0, solve(access_case, "deferred")["critical_securities_access"] - 10)
    for x in sorted(set(config["sweeps"]["L_D"]) | {access_kink}):
        add("additional_access", x, replace(access_case, L_D=x))
    for x in config['sweeps']['cost_multipliers']:
        add('resource_cost_scale',x,replace(p,**{k:getattr(p,k)*x for k in ('r_MC','r_MS','r_PC','r_PS')}))
    for x in config['sweeps']['demand_multipliers']:
        add('demand_sensitivity',x,replace(p,B=p.B*x))
        add('position_cost',x,replace(p,gamma=p.gamma*x))
        candidate=json.loads(json.dumps(config))
        candidate['demand'].pop('reference_elasticity',None)
        candidate['demand']['B']=p.B*x
        try:
            recalibrated=load_parameters(candidate)
        except ValueError as exc:
            print(f'Skipped reference-preserving B multiplier {x}: {exc}')
        else:
            add('demand_recalibrated',x,recalibrated)
    for elasticity in config['sweeps'].get('reference_elasticities',[]):
        candidate=json.loads(json.dumps(config))
        candidate['demand']['reference_elasticity']=elasticity
        add('elasticity_calibration',elasticity,load_parameters(candidate))
    for eta in [.25,.5,.75,.97]:
        add('common_netting',eta,replace(p,eta_M_D=eta,eta_P_D=eta))
    for em,ep in [(.75,0),(.75,.25),(.25,.75),(.97,.5),(.5,.97)]:
        add('netting_profiles',f'M={em}, P={ep}',replace(p,eta_M_D=em,eta_P_D=ep))
    total = p.r_MC+p.r_MS+p.r_PC+p.r_PS
    for x in [.25,.5,.75]:
        add('cost_incidence',x,replace(p,r_MC=0,r_MS=total*x,r_PC=total*(1-x),r_PS=0))
    for x in config['sweeps']['risk_benefit_bps']: add('risk',x,p)
    for profile in config['participant_profiles']:
        add('participant_profile',profile['name'],replace(p,eta_P_D=0),participant={k:v for k,v in profile.items() if k!='name'})
    # Additional coverage: pure cost cases and costless but scarce resources.
    zero = dict(r_MC=0,r_MS=0,r_PC=0,r_PS=0)
    add('cost_cases','Only market maker',replace(p,r_PC=0,r_PS=0))
    add('cost_cases','Only participant',replace(p,r_MC=0,r_MS=0))
    add('cost_cases','Reference',p)
    add('cost_cases','Positive MM cash',replace(p,r_MC=p.r_PC))
    add('cost_cases','Zero costs, H=75',replace(p,H=75,**zero))
    add('cost_cases','Zero costs, H=25',replace(p,H=25,**zero))
    for H in [10,25,75]:
        for eta in config['sweeps']['eta_M_D']:
            add('netting_capacity',f'H={H}; eta={eta}',replace(p,H=H,eta_M_D=eta))
    for H,residual in [(25,0),(75,0),(75,.5)]:
        for benefit in config['sweeps']['risk_benefit_bps']:
            risks={'deferred':dict(risk_M_bps=(residual+benefit)/2,risk_P_bps=(residual+benefit)/2),
                   'atomic':dict(risk_M_bps=residual/2,risk_P_bps=residual/2)}
            add('risk_capacity',f'H={H}, residual={residual} bp; benefit={benefit}',replace(p,H=H),risks=risks)
    profiles=[('Cash binds',25,75,75),('More cash',40,75,75),('Securities bind',75,25,75),
              ('More securities',75,40,75),('Both scarce',25,25,75),('More cash only',75,25,75),
              ('Atomic MM binds',75,75,25),('Larger buffers, atomic MM binds',100,100,25)]
    for label,C,S,H in profiles:
        add('participant_buffers',label,replace(p,H=H,eta_P_D=0),participant=dict(cash=C,securities=S,extra_cash_D=0,extra_securities_D=0))
    for scale in config['sweeps']['cost_multipliers']:
        atomic=replace(p,**{k:getattr(p,k)*scale for k in ('r_MC','r_MS','r_PC','r_PS')})
        add('atomic_cost_scale',scale,p,atomic_params=atomic)
    add('securities_low_cost',17,replace(p,r_MS=.0017/360,r_PS=.0017/360))
    with (out/'results.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    baseline = [r for r in rows if r['scenario']=='baseline']
    for r in baseline:
        print(f"{r['regime']:10s} V={r['volume']:.2f} spread={r['full_spread_bps']:.3f} bp effective={r['participant_effective_cost_bps']:.3f} bp")
    if not args.no_plots:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({
            "font.size": 12,
            "axes.labelsize": 13,
            "xtick.labelsize": 11,
            "ytick.labelsize": 11,
            "legend.fontsize": 11,
            "axes.titlesize": 13,
            "lines.linewidth": 1.6,
        })
        excluded = {
            "baseline",
            "participant_profile",
            "cost_cases",
            "netting_capacity",
            "risk_capacity",
            "participant_buffers",
            "netting_profiles",
        }

        xlabels = {
            "elasticity_calibration": "Reference elasticity magnitude",
            "common_netting": "Common deferred netting",
            "initial_securities": "Initial securities H",
            "additional_access": r"Additional access $L_D$",
            "mm_netting": "Market-maker netting",
            "participant_netting": "Participant netting",
            "resource_cost_scale": "Cost multiplier",
            "demand_sensitivity": r"Multiplier on $B$",
            "position_cost": r"Multiplier on $\gamma$",
            "demand_recalibrated": r"Multiplier on $B$",
            "cost_incidence": r"Market-maker cost share $\omega$",
            "risk": r"Risk-cost saving $\kappa$ (bp)",
            "atomic_cost_scale": "Atomic cost multiplier",
            "securities_low_cost": "Annual securities fee (bp)",
        }

        metrics = [
            ("volume", "Realised volume"),
            ("full_spread_bps", "Full spread (bp)"),
            ("participant_effective_cost_bps", "Effective cost (bp)"),
        ]

        netting_rows = [
            row for row in rows
            if row["scenario"] in {"mm_netting", "participant_netting"}
        ]

        netting_y_limits = {}

        for key, _ in metrics:
            values = [row[key] for row in netting_rows]
            lower = min(values)
            upper = max(values)
            padding = 0.05 * max(upper - lower, abs(upper) * 0.01, 1e-9)
            netting_y_limits[key] = (lower - padding, upper + padding)

        for scenario in sorted(
            {r["scenario"] for r in rows} - excluded
        ):
            fig, axes = plt.subplots(
                1, 3,
                figsize=(9, 3.3),
                layout="constrained",
            )

            for regime in ("deferred", "atomic"):
                group = sorted(
                    (
                        r for r in rows
                        if r["scenario"] == scenario
                        and r["regime"] == regime
                    ),
                    key=lambda r: r["x"],
                )

                for ax, (key, ylabel) in zip(axes, metrics):
                    ax.plot(
                        [r["x"] for r in group],
                        [r[key] for r in group],
                        marker="o",
                        markersize=4,
                        label=regime.title(),
                        **REGIME_STYLE[regime],
                    )
                    ax.set_ylabel(ylabel)
                    ax.set_xlabel(
                        xlabels.get(
                            scenario,
                            scenario.replace("_", " ").title(),
                        )
                    )
                    ax.grid(alpha=0.2)

            if scenario == "initial_securities":
                atomic_threshold = (
                    solve(p, "atomic")["critical_securities_access"]
                )

                axes[0].axvline(
                    atomic_threshold,
                    color="gray",
                    linestyle="--",
                    linewidth=1,
                )

            if scenario == "additional_access":
                axes[0].axvline(access_kink, color=REGIME_STYLE["deferred"]["color"],
                                linestyle=":", linewidth=1)

            # Keep the legend short and inside the plotting area.
            axes[0].legend(
                loc="best",
                frameon=False,
            )

            if scenario in {"mm_netting", "participant_netting"}:
                for ax, (key, _) in zip(axes, metrics):
                    ax.set_ylim(netting_y_limits[key])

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
    from reporting import report, extra_figures
    if not args.no_plots:
        extra_figures(rows,out)
    analyses = analyse(p, config, out, plots=not args.no_plots)
    report(rows,p,out,plots=not args.no_plots, analyses=analyses)
    print(f'Outputs: {out}')
    print('Open results_overview.html for readable tables and figures.')

if __name__ == '__main__':
    main()
