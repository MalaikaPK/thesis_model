"""Numerical illustration of Chapter 5; all parameter values are illustrative."""
from dataclasses import dataclass, replace
import csv
from pathlib import Path


@dataclass(frozen=True)
class Parameters:
    A: float = 100.0
    B: float = 10.0
    gamma: float = 0.02
    securities_stock: float = 25.0  # S_bar_M
    r_m_cash: float = 0.4
    r_m_securities: float = 0.6
    r_p_cash: float = 0.6
    r_p_securities: float = 0.4
    m_m: float = 0.0
    m_p: float = 0.0
    eta_deferred: float = 0.5
    tau_deferred: float = 1.0
    tau_atomic: float = 0.0


def evaluate(p: Parameters, regime: str) -> dict:
    if regime not in ("deferred", "atomic"):
        raise ValueError("regime must be deferred or atomic")
    if p.A <= 0 or p.B <= 0 or p.gamma < 0 or p.securities_stock < 0:
        raise ValueError("A, B must be positive; gamma and stock nonnegative")
    if not 0 < p.eta_deferred < 1 or p.tau_deferred < p.tau_atomic or p.tau_atomic < 0:
        raise ValueError("Require 0 < eta_D < 1 and tau_D >= tau_A >= 0")
    rates = (p.r_m_cash, p.r_m_securities, p.r_p_cash, p.r_p_securities, p.m_m, p.m_p)
    if any(x < 0 for x in rates):
        raise ValueError("Resource and risk cost coefficients must be nonnegative")
    eta = p.eta_deferred if regime == "deferred" else 0.0
    tau = p.tau_deferred if regime == "deferred" else p.tau_atomic
    resource_m = (1 - eta) * (p.r_m_cash + p.r_m_securities) / 2
    resource_p = (1 - eta) * (p.r_p_cash + p.r_p_securities) / 2
    risk_m, risk_p = p.m_m * tau, p.m_p * tau
    cost_m, cost_p = resource_m + risk_m, resource_p + risk_p
    # Demand V(s) = max(0, A - B(s/2 + cost_p)).
    v_unconstrained = max(0.0, (p.A - p.B * (cost_m + cost_p)) / (2 + p.gamma * p.B))
    v_capacity = 2 * p.securities_stock / (1 - eta)
    volume = min(v_unconstrained, v_capacity)
    binding = v_unconstrained > v_capacity + 1e-10
    if volume == 0:
        # No positive trade; a unique quoted spread is not defined by the model.
        spread = None
        effective_cost = None
        profit = 0.0
    else:
        spread = (2 * ((p.A - volume) / p.B - cost_p) if binding
                  else 2 * (cost_m + (p.gamma + 1 / p.B) * volume))
        effective_cost = spread / 2 + cost_p
        profit = (spread / 2 - cost_m) * volume - p.gamma * volume**2 / 2
        if spread < -1e-9:
            raise ValueError("Negative spread: parameterisation violates model assumptions")
    return dict(regime=regime, eta=eta, tau=tau,
                resource_cost_m=resource_m, resource_cost_p=resource_p,
                risk_cost_m=risk_m, risk_cost_p=risk_p,
                total_cost_m=cost_m, total_cost_p=cost_p,
                v_unconstrained=v_unconstrained, v_capacity=v_capacity,
                securities_required=(1 - eta) * volume / 2,
                volume=volume, capacity_binding=binding,
                spread=spread, effective_participant_cost=effective_cost,
                market_maker_profit=profit)


def threshold(p: Parameters) -> dict:
    risk_benefit = (p.m_m + p.m_p) * (p.tau_deferred - p.tau_atomic)
    netting_benefit = p.eta_deferred * (
        p.r_m_cash + p.r_m_securities + p.r_p_cash + p.r_p_securities) / 2
    return dict(risk_benefit=risk_benefit, netting_benefit=netting_benefit,
                atomic_higher_unconstrained_volume=risk_benefit > netting_benefit)


def scenarios():
    base = Parameters()
    return {
        "baseline": base,
        "market_maker_cost": replace(base, r_m_cash=0.8, r_m_securities=0.8,
                                      r_p_cash=0.2, r_p_securities=0.2),
        "participant_cost": replace(base, r_m_cash=0.2, r_m_securities=0.2,
                                     r_p_cash=0.8, r_p_securities=0.8),
        "cheap_mm_cash": replace(base, r_m_cash=0.0),
        "binding_capacity": replace(base, securities_stock=18.0),
        "risk_benefit": replace(base, m_m=0.8, m_p=0.8),
        "risk_benefit_capacity": replace(base, m_m=0.8, m_p=0.8,
                                         securities_stock=18.0),
        "zero_cost_capacity": replace(base, r_m_cash=0.0, r_m_securities=0.0,
                                      r_p_cash=0.0, r_p_securities=0.0,
                                      securities_stock=18.0),
    }


def main():
    rows = []
    for name, p in scenarios().items():
        t = threshold(p)
        for regime in ("deferred", "atomic"):
            rows.append({"scenario": name, **evaluate(p, regime), **t})
    output = Path(__file__).resolve().parent / "results.csv"
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {output}")
    print(f"{'scenario':25} {'regime':9} {'V*':>8} {'spread':>9} {'t_P':>9} {'binds':>6}")
    for r in rows:
        fmt = lambda x: f"{x:.3f}" if x is not None else "n/a"
        print(f"{r['scenario']:25} {r['regime']:9} {r['volume']:8.3f} "
              f"{fmt(r['spread']):>9} {fmt(r['effective_participant_cost']):>9} "
              f"{str(r['capacity_binding']):>6}")


if __name__ == "__main__":
    main()
