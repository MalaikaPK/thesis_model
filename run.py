"""Run from VS Code terminal: python run.py (all paths relative to this file)."""
import argparse
import csv
import json
from dataclasses import asdict, replace
from pathlib import Path
from model import load_parameters, solve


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
    def add(scenario,x,params,**kwargs):
        for regime in ('deferred','atomic'):
            options = dict(kwargs)
            if scenario == 'risk':
                options = dict(risk_M_bps=x/2,risk_P_bps=x/2) if regime == 'deferred' else {}
            rows.append(dict(scenario=scenario,x=x,**solve(params,regime,**options)))
    add('baseline',0,p)
    for x in config['sweeps']['eta_D']: add('netting',x,replace(p,eta_D=x))
    for x in config['sweeps']['H']: add('initial_securities',x,replace(p,H=x))
    for x in config['sweeps']['L_D']: add('additional_access',x,replace(p,H=10,eta_D=.5,L_D=x))
    for x in config['sweeps']['cost_multipliers']:
        add('resource_cost_scale',x,replace(p,**{k:getattr(p,k)*x for k in ('r_MC','r_MS','r_PC','r_PS')}))
    for x in config['sweeps']['demand_multipliers']:
        add('demand_sensitivity',x,replace(p,B=p.B*x))
        add('position_cost',x,replace(p,gamma=p.gamma*x))
    total = p.r_MC+p.r_MS+p.r_PC+p.r_PS
    for x in [.25,.5,.75]:
        add('cost_incidence',x,replace(p,r_MC=0,r_MS=total*x,r_PC=total*(1-x),r_PS=0))
    for x in config['sweeps']['risk_benefit_bps']: add('risk',x,p)
    for profile in config['participant_profiles']:
        add('participant_profile',profile['name'],p,participant={k:v for k,v in profile.items() if k!='name'})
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
        for scenario in sorted({r['scenario'] for r in rows}-{'baseline','participant_profile'}):
            fig, axes = plt.subplots(1,3,figsize=(12,3.5))
            for regime in ('deferred','atomic'):
                group = sorted((r for r in rows if r['scenario']==scenario and r['regime']==regime),key=lambda r:r['x'])
                for ax,key,label in zip(axes,['volume','full_spread_bps','participant_effective_cost_bps'],['Volume (normalised units)','Full spread (bp)','Effective participant cost (bp)']):
                    ax.plot([r['x'] for r in group],[r[key] for r in group],marker='o',label=regime.title())
                    ax.set_ylabel(label);ax.set_xlabel(scenario.replace('_',' '));ax.grid(alpha=.2)
            axes[0].legend()
            fig.suptitle('Illustrative scenario: '+scenario.replace('_',' '))
            fig.tight_layout()
            fig.savefig(out/f'{scenario}.png',dpi=180)
            fig.savefig(out/f'{scenario}.pdf')
            plt.close(fig)
    print(f'Outputs: {out}')

if __name__ == '__main__':
    main()
