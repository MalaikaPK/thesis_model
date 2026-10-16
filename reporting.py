"""Readable report and focused Chapter 6 figures; no extra dependencies."""
import csv
import html
from pathlib import Path

LABELS = {
 'baseline':'Baseline comparison', 'mm_netting':'Market-maker netting (participant netting fixed)', 'participant_netting':'Participant netting (market-maker netting fixed)', 'demand_recalibrated':'Alternative reference-preserving demand calibrations', 'securities_low_cost':'Historical low securities borrowing fee',
 'initial_securities':'Initial securities H', 'additional_access':'Additional access L_D (H=10, eta_D=0.5)',
 'resource_cost_scale':'Common resource-cost multiplier', 'demand_sensitivity':'Demand sensitivity B multiplier',
 'position_cost':'Position cost gamma multiplier', 'cost_incidence':'Market maker share of total resource costs',
 'risk':'Deferred risk cost; atomic risk cost zero', 'participant_profile':'Participant resource profiles',
 'cost_cases':'Separate resource-cost configurations', 'netting_capacity':'Netting and initial availability',
 'risk_capacity':'Risk benefit and atomic capacity', 'participant_buffers':'Separate cash and securities constraints',
 'atomic_cost_scale':'Atomic resource-cost multiplier (deferred unchanged)'}
NOTES = {
 'baseline':'Compare volume, full spread and total effective participant cost. Narrower spread need not mean cheaper trading.',
 'cost_cases':'The same A, B and gamma are retained. Only market maker / only participant cases remove costs; they do not hold total cost fixed. Zero costs are shown with ample and scarce securities.',
 'netting_capacity':'Same H in both regimes. Gross atomic capacity is 2H. Netting can affect both cost and delivery capacity.',
 'risk_capacity':'Deferred total risk cost is atomic residual risk plus the stated benefit; both are split equally between agents. Atomic can have higher actual volume only if the risk threshold and capacity condition hold.',
 'participant_buffers':'Participant netting is zero; demand parameters remain at the reference values. Cash and securities buffer limits use no cross-investor netting. More of one buffer helps only if the other buffer and MM capacity permit.',
 'atomic_cost_scale':'Changes effective atomic resource costs directly. This can represent lower effective resource-use duration; the program does not simulate reuse.',
 'demand_recalibrated':'A and gamma are recalibrated for each B to retain deferred V=100 and spread=5 bp. Invalid positive-gamma calibrations are skipped.',
 'participant_profile':'Participant netting is set to zero to match the unnetted buffer extension; A, B and gamma stay fixed.',
 'demand_sensitivity':'B is changed while A and gamma remain fixed; this is not a recalibration to the same benchmark.',
 'position_cost':'Gamma is varied with all other demand parameters fixed.'}


def report(rows,p,out,plots=True):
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
    params=''.join(f'<li>{k}: {v:.8g}</li>' for k,v in vars(p).items())
    threshold=(p.eta_M_D*(p.r_MC+p.r_MS)+p.eta_P_D*(p.r_PC+p.r_PS))/2*10000
    doc=f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Chapter 6 results</title><style>body{{font:16px system-ui;max-width:1250px;margin:40px auto;padding:0 20px;color:#172e42;background:#f7f9fc}}section{{background:white;padding:22px;margin:24px 0;border-radius:10px}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{padding:10px;text-align:left;border-bottom:1px solid #dde4ed}}th{{background:#edf2f8}}img{{width:100%;height:auto}}.scroll{{overflow:auto}}details{{padding:15px;background:white}}@media print{{body{{background:white}}section{{break-inside:avoid}}}}</style><h1>Chapter 6 — numerical results</h1><p>Illustrative scenarios, not empirical estimates. Start with the baseline, then inspect cost and capacity mechanisms. All spreads and per-unit costs are relative to p=1; volume is in normalised security units.</p><p><b>How to read:</b> Actual volume is constrained by demand and available resources. Unconstrained volume excludes capacity limits. Effective participant cost includes half-spread and participant resource/risk costs. “None” means no capacity is strictly below preferred volume.</p><p>Benchmark risk-benefit threshold: <b>{threshold:.4f} bp per unit traded</b>. This threshold alone does not guarantee higher actual atomic volume.</p><details><summary>Resolved parameters</summary><ul>{params}</ul></details>{''.join(sections)}<p>summary.csv provides rounded-view columns for comparison; results.csv retains full precision and components. For thesis figures use the matching PDFs. Aggregate gross/effective deliveries are not peak funding stocks.</p></html>'''
    (out/'results_overview.html').write_text(doc)


def extra_figures(rows,out):
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 12,
        "axes.labelsize": 13,
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "legend.fontsize": 11,
        "axes.titlesize": 13,
    })
    for scenario in ['cost_cases','participant_profile','participant_buffers']:
        group=[r for r in rows if r['scenario']==scenario]
        labels=list(dict.fromkeys(r['x'] for r in group))
        fig,axes=plt.subplots(1,3,figsize=(15,5.5))
        for ax,key,label in zip(axes,['volume','full_spread_bps','participant_effective_cost_bps'],['Actual volume','Full spread (bp)','Effective cost (bp)']):
            for i,regime in enumerate(['deferred','atomic']):
                values=[next(r[key] for r in group if r['x']==x and r['regime']==regime) for x in labels]
                ax.bar([j+(i-.5)*.36 for j in range(len(labels))],values,width=.36,label=regime.title())
                ax.set_xticks(range(len(labels)),labels,rotation=45,ha="right",fontsize=10,)
            ax.set_ylabel(label);ax.grid(axis='y',alpha=.2)
        axes[0].legend();fig.suptitle(LABELS[scenario]);fig.tight_layout()
        fig.savefig(out/f'{scenario}.png',dpi=180);fig.savefig(out/f'{scenario}.pdf');plt.close(fig)
    for scenario in ['netting_capacity','risk_capacity']:
        group=[r for r in rows if r['scenario']==scenario]
        # Labels encode fixed availability/residual risk followed by the swept value.
        groups=list(dict.fromkeys(r['x'].rsplit('; ',1)[0] for r in group))
        fig,axes=plt.subplots(1,len(groups),figsize=(4*len(groups),3.8),squeeze=False)
        for ax,label in zip(axes[0],groups):
            for regime in ['deferred','atomic']:
                subset=[r for r in group if r['regime']==regime and r['x'].rsplit('; ',1)[0]==label]
                xs=[float(r['x'].rsplit('=',1)[1]) for r in subset]
                ax.plot(xs,[r['volume'] for r in subset],marker='o',label=regime.title())
                if regime=='atomic':ax.plot(xs,[r['volume_unconstrained'] for r in subset],':',color='gray',label='Atomic unconstrained')
            ax.set_title(label,fontsize=9);ax.set_ylabel('Actual volume');ax.set_xlabel('Netting' if scenario=='netting_capacity' else 'Risk benefit (bp)');ax.grid(alpha=.2)
        axes[0][0].legend(fontsize=10);fig.tight_layout()
        fig.savefig(out/f'{scenario}.png',dpi=180);fig.savefig(out/f'{scenario}.pdf');plt.close(fig)
