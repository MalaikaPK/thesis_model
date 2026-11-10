"""Chapter 3 static equilibrium. Prices/costs are fractions of p=1.
Gross deliveries are not peak funding stocks. Atomic peak deliveries depend on a fixed, volume-scaled sequence.
"""
from dataclasses import dataclass, asdict
from math import isfinite


def cost_from_spec(spec):
    mode = spec.get('mode', 'direct_bps')
    if mode == 'direct_bps':
        r = spec['value_bps'] / 10000
    elif mode == 'annual':
        if spec['day_basis'] not in (360, 365):
            raise ValueError('day_basis must be 360 or 365')
        if spec['effective_days'] < 0:
            raise ValueError('effective_days must be nonnegative')
        r = spec['annual_percent'] / 100 * spec['effective_days'] / spec['day_basis']
    else:
        raise ValueError(f'Unknown cost mode: {mode}')
    if not isfinite(r) or r < 0:
        raise ValueError('Resource costs must be finite and nonnegative')
    return r


@dataclass(frozen=True)
class Parameters:
    A: float
    B: float
    gamma: float
    eta_M_D: float
    eta_P_D: float
    eta_M_A: float
    eta_P_A: float
    H: float
    L_D: float
    r_MC: float
    r_MS: float
    r_PC: float
    r_PS: float
    alpha_A: float = 0.5

    def validate(self):
        if not all(isfinite(v) for v in asdict(self).values()):
            raise ValueError('All parameters must be finite')
        if self.A <= 0 or self.B <= 0 or self.gamma <= 0:
            raise ValueError('A, B and gamma must be positive')
        if not 0 <= self.eta_M_D < 1 or not 0 <= self.eta_P_D < 1 or self.eta_M_A != 0 or self.eta_P_A != 0:
            raise ValueError('Deferred netting must be in [0, 1) and atomic netting must be zero')
        if not 0 <= self.alpha_A <= 0.5:
            raise ValueError('Atomic peak delivery share must be in [0, 0.5]')
        if min(self.H, self.L_D, self.r_MC, self.r_MS, self.r_PC, self.r_PS) < 0:
            raise ValueError('Availability and resource costs must be nonnegative')


def load_parameters(config):
    r = {k: cost_from_spec(v) for k, v in config['resources'].items()}
    d = config['demand']
    eta_M = config['eta_M_D']
    eta_P = config['eta_P_D']
    if d['mode'] == 'reference':
        V = d['reference_volume']
        s = d['reference_full_spread_bps'] / 10000
        cp_ref = (1-eta_P)*(r['r_PC']+r['r_PS'])/2
        B = d['reference_elasticity']*V/(s/2+cp_ref) if 'reference_elasticity' in d else d['B']
        if B <= 0 or V <= 0 or not 0 <= eta_M < 1 or not 0 <= eta_P < 1:
            raise ValueError('Invalid reference targets')
        cm = (1-eta_M)*(r['r_MC']+r['r_MS'])/2
        cp = (1-eta_P)*(r['r_PC']+r['r_PS'])/2
        gamma = (s/2-cm)/V-1/B
        A = V+B*(s/2+cp)
        if 2*(config['H']+config['L_D'])/(1-eta_M) < V:
            raise ValueError('Reference volume exceeds deferred capacity')
    elif d['mode'] == 'direct':
        A, B, gamma = d['A'], d['B'], d['gamma']
    else:
        raise ValueError('Demand mode must be reference or direct')
    p = Parameters(A, B, gamma, eta_M, eta_P, config.get('eta_M_A',0), config.get('eta_P_A',0), config['H'], config['L_D'], **r, alpha_A=config.get('alpha_A', 0.5))
    p.validate()
    return p


def solve(p, regime, risk_M_bps=0, risk_P_bps=0, participant=None):
    p.validate()
    if regime not in ('deferred', 'atomic'):
        raise ValueError('Unknown regime')
    if min(risk_M_bps, risk_P_bps) < 0 or not all(isfinite(x) for x in (risk_M_bps,risk_P_bps)):
        raise ValueError('Invalid risk cost')
    eta_M = p.eta_M_D if regime == 'deferred' else p.eta_M_A
    eta_P = p.eta_P_D if regime == 'deferred' else p.eta_P_A
    K = p.H+p.L_D if regime == 'deferred' else p.H
    cm_resource = (1-eta_M)*(p.r_MC+p.r_MS)/2
    cp_resource = (1-eta_P)*(p.r_PC+p.r_PS)/2
    cm = cm_resource+risk_M_bps/10000
    cp = cp_resource+risk_P_bps/10000
    vu = max(0., (p.A-p.B*(cm+cp))/(2+p.gamma*p.B))
    delivery_share = (1-eta_M)/2 if regime == "deferred" else p.alpha_A
    cap_M = K/delivery_share if delivery_share else float("inf")
    cap_P = float('inf')
    if participant is not None:
        if eta_P != 0:
            raise ValueError('Participant buffer extension requires zero participant netting')
        if any(not isfinite(x) or x < 0 for x in participant.values()):
            raise ValueError('Participant buffers must be finite and nonnegative')
        C, S = participant['cash'], participant['securities']
        if regime == 'deferred':
            C += participant['extra_cash_D']
            S += participant['extra_securities_D']
        cap_P = 2*min(C,S)  # p=1; no cross-investor netting factor
    v = min(vu,cap_M,cap_P)
    # Nonnegative spread; at zero volume report the demand choke quote.
    half = max(0.,(p.A-v)/p.B-cp)
    binding = v < vu-1e-9
    total_gap = vu-v
    mm_gap = max(0.,vu-cap_M)
    cap = min(cap_M,cap_P)
    shadow = (2/p.B+p.gamma)*max(0.,vu-cap)/delivery_share if cap_M < cap_P and cap_M < vu else 0.
    # At tied caps, expanding MM access alone cannot increase volume: right derivative is zero.
    vu_mc = max(0.,(p.A-p.B*(cm+cp))/(1+p.gamma*p.B))
    fm = (1-eta_M)*v/2
    fp = (1-eta_P)*v/2
    return dict(regime=regime, eta_M=eta_M, eta_P=eta_P, volume_unconstrained=vu, volume=v,
        mm_coverage=cap_M/vu if vu>0 else '',
        participant_coverage=cap_P/vu if participant is not None and vu>0 else '',
        capacity_volume_shortfall=total_gap, mm_capacity_shortfall=mm_gap,
        capacity_effective_cost_wedge_bps=total_gap/p.B*10000,
        capacity_spread_wedge_bps=2*total_gap/p.B*10000,
        critical_securities_access=delivery_share*vu,
        peak_securities_requirement=delivery_share*v,
        securities_shadow_value=shadow,
        local_demand_elasticity=p.B*(half+cp)/v if v>0 else '',
        mc_volume_unconstrained=vu_mc,
        mc_full_spread_unconstrained_bps=2*(cm+p.gamma*vu_mc)*10000,
        full_spread_bps=2*half*10000, half_spread_bps=half*10000,
        mm_direct_resource_cost_bps=cm_resource*10000,
        mm_marginal_position_cost_u_bps=p.gamma*vu*10000,
        demand_markup_u_bps=(vu/p.B)*10000,
        half_spread_decomposition_u_bps=(cm+p.gamma*vu+vu/p.B)*10000,
        participant_effective_cost_bps=(half+cp)*10000,
        mm_capacity=cap_M, participant_capacity=cap_P if participant else '',
        mm_binds=binding and abs(v-cap_M)<1e-9,
        participant_binds=binding and abs(v-cap_P)<1e-9,
        mm_cash_requirement=fm, mm_securities_requirement=fm,
        participant_baseline_aggregate_cash_requirement=fp,
        participant_baseline_aggregate_securities_requirement=fp,
        participant_buffer_cash_need=v/2, participant_buffer_securities_need=v/2,
        mm_cost_per_trade_bps=cm*10000, participant_cost_per_trade_bps=cp*10000,
        spread_revenue=half*v, resource_cost_M=cm_resource*v,
        risk_cost_M=risk_M_bps/10000*v, position_cost=p.gamma*v*v/2,
        profit=half*v-cm*v-p.gamma*v*v/2)
