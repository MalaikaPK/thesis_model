"""Analytical boundaries and continuous sensitivity figures for Chapter 4."""
import csv
from dataclasses import replace

import numpy as np

from model import solve
from reporting import KU_GREY, KU_RED, REGIME_STYLE
from fractions import Fraction


def save_csv(out, name, headers, rows):
    with (out / f"{name}.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def spread_crossings(p, deferred, atomic, max_h):
    """Find isolated equal-quote points in the positive-trading region."""
    knots = sorted({
        0, max_h,
        np.clip(deferred["critical_securities_access"] - p.L_D, 0, max_h),
        np.clip(atomic["critical_securities_access"], 0, max_h),
    })

    def difference(h):
        case = replace(p, H=h)
        return (solve(case, "atomic")["full_spread_bps"]
                - solve(case, "deferred")["full_spread_bps"])

    roots = set()
    for left, right in zip(knots, knots[1:]):
        low, high = difference(left), difference(right)
        if abs(low) < 1e-10 and abs(high) < 1e-10:
            continue  # An interval of equality has no isolated crossing.
        if low * high <= 0 or min(abs(low), abs(high)) < 1e-10:
            root = np.clip(left - low * (right - left) / (high - low), left, right)
            case = replace(p, H=root)
            if min(solve(case, regime)["volume"] for regime in REGIME_STYLE) > 0:
                roots.add(round(float(root), 12))
    return sorted(roots)


def analyse(p, config, out, plots=True):
    thresholds = []
    figures = []
    atomic = solve(p, "atomic")
    deferred = solve(p, "deferred")
    r_m = p.r_MC + p.r_MS
    r_p = p.r_PC + p.r_PS
    slope = 2 / p.B + p.gamma
    gross_cost = (r_m + r_p) / 2
    deferred_cost = ((1 - p.eta_M_D) * r_m + (1 - p.eta_P_D) * r_p) / 2

    def figure(name, title, draw):
        figures.append((name, title))
        if plots:
            import matplotlib.pyplot as plt
            fig = draw(plt)
            for extension in ("png", "pdf"):
                fig.savefig(out / f"{name}.{extension}", dpi=200, bbox_inches="tight")
            plt.close(fig)

    # Analytical boundaries at fixed demand primitives and slack capacities.
    eta = np.unique(np.r_[np.linspace(0, .99, 101), p.eta_M_D, p.eta_P_D])
    em, ep = np.meshgrid(eta, eta)
    delta_m = em * r_m / 2
    delta_p = ep * r_p / 2
    reduction = (delta_m + delta_p) / gross_cost if gross_cost else np.full_like(em, np.nan)
    spread = 20000 * (delta_m - (1 + p.gamma * p.B) * delta_p) / (2 + p.gamma * p.B)
    spread_mc = 20000 * (delta_m - p.gamma * p.B * delta_p) / (1 + p.gamma * p.B)
    risk_u = 10000 * (delta_m + delta_p)
    save_csv(out, "netting_grid",
             ["eta_M_D", "eta_P_D", "atomic_cost_reduction_at_tie", "spread_gap_bp",
              "mc_spread_gap_bp", "risk_benefit_at_volume_tie_bp"],
             zip(em.flat, ep.flat, reduction.flat, spread.flat, spread_mc.flat, risk_u.flat))

    def draw_netting(plt):
        from matplotlib.colors import LinearSegmentedColormap
        sequential = LinearSegmentedColormap.from_list("ku_red", ["#ffffff", KU_RED])
        diverging = LinearSegmentedColormap.from_list("ku_gap", [KU_GREY, "#ffffff", KU_RED])
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
        limit = max(np.max(np.abs(spread)), 1e-9)
        for ax, values, title, cmap, limits in [
            (axes[0], 100 * reduction, "Cost reduction at volume tie (%)", sequential, (0, 100)),
            (axes[1], spread, "Full-spread gap (bp)", diverging, (-limit, limit)),
        ]:
            chart = ax.pcolormesh(em, ep, values, cmap=cmap, vmin=limits[0], vmax=limits[1],
                                  shading="nearest")
            colourbar = fig.colorbar(chart, ax=ax, shrink=0.9)
            colourbar.ax.tick_params(labelsize=11)
            ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Market-maker deferred netting",
                   ylabel="Participant deferred netting", title=title)
            ax.scatter(p.eta_M_D, p.eta_P_D, color="#1d1d1d", edgecolors="white", zorder=4,
                       label="Reference")
        if r_p:
            for factor, style, label in [
                (1 + p.gamma * p.B, "-", "Profit-maximising tie"),
                (p.gamma * p.B, "--", "Marginal-cost tie"),
            ]:
                axes[1].plot(eta, eta * r_m / (factor * r_p), color="#1d1d1d",
                             linestyle=style, label=label)
        axes[0].legend(loc="upper left", frameon=False)
        axes[1].legend(loc="upper left", frameon=False)
        return fig

    figure("netting_thresholds", "Joint netting, resource costs and pricing", draw_netting)
    for participant_eta in sorted({0, .25, p.eta_P_D}):
        delta = (p.eta_M_D * r_m + participant_eta * r_p) / 2
        label = f"eta_M_D={p.eta_M_D:g}, eta_P_D={participant_eta:g}"
        if gross_cost:
            thresholds.append(("resource_cost", label, 1 - delta / gross_cost, "atomic cost multiplier at tie"))
        thresholds.append(("risk", label, delta * 10000, "bp at desired-volume tie"))
    if r_p:
        for factor, rule in [(1 + p.gamma * p.B, "profit-maximising"), (p.gamma * p.B, "marginal cost")]:
            thresholds.append(("spread", rule, p.eta_M_D * r_m / (factor * r_p),
                               "eta_P_D at tie; feasible only in [0,1)"))

    # Atomic capacity under sequences scaled proportionally with total volume.
    alphas = tuple(dict.fromkeys((p.alpha_A, .5, .25, .125)))
    max_h = max(75, p.H, deferred["critical_securities_access"],
                .5 * atomic["volume_unconstrained"])
    h_deferred = max(0, deferred["critical_securities_access"] - p.L_D)
    thresholds.append(("H", "deferred capacity ceases binding", h_deferred, "securities"))
    l_case = solve(replace(p, H=10), "deferred")
    thresholds.append(("L_D", "deferred capacity ceases binding at H=10",
                       max(0, l_case["critical_securities_access"] - 10), "securities"))
    capacity_data = {}
    for alpha in alphas:
        case = replace(p, alpha_A=alpha)
        h_atomic = alpha * atomic["volume_unconstrained"]
        roots = spread_crossings(case, deferred, solve(case, "atomic"), max_h)
        thresholds.append(("H", f"atomic capacity ceases binding; alpha={alpha:g}", h_atomic, "securities"))
        thresholds.extend(("H", f"realised spread tie; alpha={alpha:g}", h, "securities") for h in roots)
        hs = np.unique(np.r_[np.linspace(0, max_h, 241), h_deferred, h_atomic, roots, p.H, 25])
        capacity_data[alpha] = [
            (h, solve(replace(case, H=h), "deferred"), solve(replace(case, H=h), "atomic"))
            for h in hs
        ]
    save_csv(out, "sequence_grid", ["alpha", "H", "regime", "volume", "full_spread_bp",
                                   "effective_cost_bp", "capacity_binds"],
             ((alpha, h, row["regime"], row["volume"], row["full_spread_bps"] if row["volume"] else "",
               row["participant_effective_cost_bps"] if row["volume"] else "", row["mm_binds"])
              for alpha, group in capacity_data.items() for h, d, a in group for row in (d, a)))

    def draw_sequence(plt):
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
        for ax, key, ylabel in zip(axes, ("volume", "full_spread_bps"), ("Realised volume", "Full spread (bp)")):
            for alpha, line in zip(alphas, ("-", "--", ":", "-.")):
                rows = capacity_data[alpha]
                ax.plot(
                        [h for h, _, _ in rows],
                        [a[key] if a["volume"] or key == "volume" else np.nan for _, _, a in rows],
                        color=KU_RED,
                        linestyle=line,
                        label=rf"Atomic, $\alpha_A={Fraction(alpha).limit_denominator()}$",
                    )
            rows = capacity_data[alphas[0]]
            ax.plot([h for h, _, _ in rows],
                    [d[key] if d["volume"] or key == "volume" else np.nan for _, d, _ in rows],
                    **REGIME_STYLE["deferred"], label="Deferred net")
            ax.axvline(h_deferred, color=KU_GREY, linewidth=.7, alpha=.6)
            ax.axvline(p.alpha_A * atomic["volume_unconstrained"], color=KU_RED, linewidth=.7, alpha=.6)
            ax.set(xlabel="Initial securities access H", ylabel=ylabel, xlim=(0, max_h))
            ax.grid(alpha=.18)
        axes[0].legend(frameon=False, loc="lower right")
        for crossing in spread_crossings(p, deferred, atomic, max_h):
            row = solve(replace(p, H=crossing), "atomic")
            axes[1].scatter(crossing, row["full_spread_bps"], color="#1d1d1d", s=18, zorder=5)
        return fig

    figure("sequence_thresholds", "Delivery sequence and initial securities access", draw_sequence)

    # Deferred risk cost rises by the benefit, with zero residual risk in atomic.
    # Given realised atomic volume vA, deferred falls below vA if its capacity
    # is already below vA or if its preferred volume falls below vA.
    def realised_risk_boundary(h, alpha, eta_p):
        case = replace(p, H=h, alpha_A=alpha, eta_P_D=eta_p)
        a = solve(case, "atomic")["volume"]
        d = solve(case, "deferred")
        if not a:
            return np.nan, "atomic cannot strictly exceed deferred"
        if d["mm_capacity"] < a:
            return 0., "atomic leads at zero benefit"
        critical = 10000 * slope * (d["volume_unconstrained"] - a)
        if critical < 0:
            return 0., "atomic leads at zero benefit"
        return critical, "strictly above threshold"

    risk_h = np.unique(np.r_[np.linspace(0, max_h, 241), h_deferred, 25, p.H])
    risk_data = {
        (alpha, eta_p): [(h, *realised_risk_boundary(h, alpha, eta_p)) for h in risk_h]
        for alpha in alphas for eta_p in dict.fromkeys((p.eta_P_D, 0.))
    }
    save_csv(out, "risk_capacity_grid", ["alpha", "eta_P_D", "H", "benefit_threshold_bp", "condition"],
             ((alpha, eta_p, h, value, condition) for (alpha, eta_p), rows in risk_data.items()
              for h, value, condition in rows))

    def draw_risk(plt):
        fig, ax = plt.subplots(figsize=(8, 4.3), layout="constrained")
        alternative_alpha_color = "#2F6570"

        for (alpha, eta_p), rows in risk_data.items():
            if alpha not in (p.alpha_A, 0.25):
                continue

            ax.plot(
                [h for h, _, _ in rows],
                [v for _, v, _ in rows],
                color=KU_RED if alpha == p.alpha_A else alternative_alpha_color,
                linestyle="-" if eta_p == p.eta_P_D else "--",
                label=rf"$\alpha_A = {alpha:g},\ \eta_{{P,D}} = {eta_p:g}$",
            )

        ax.set(
            xlabel=r"Initial securities access $H$",
            ylabel="Required risk saving (bp)",
        )
        ax.grid(alpha=0.18)
        ax.legend(frameon=False)
        return fig

    figure("risk_thresholds", "Risk savings needed for higher realised volume", draw_risk)

    # Extra initial access x is bought at a constant reservation price. This
    # price covers reserving the buffer, separate from per-trade resource costs.
    base_h = 25
    price_rows = {}
    for alpha in alphas:
        if not alpha:
            continue
        vu = atomic["volume_unconstrained"]
        cutoff = slope * max(0, vu - base_h / alpha) / alpha * 10000
        thresholds.append(("access_price", f"no extra buffer; H0=25, alpha={alpha:g}", cutoff,
                           "bp per security reserved"))
        prices = np.unique(np.r_[np.linspace(0, max(4, cutoff), 151), cutoff])
        rows = []
        for price in prices:
            optimal_access = max(base_h, alpha * (vu - alpha * price / (10000 * slope)))
            outcome = solve(replace(p, H=optimal_access, alpha_A=alpha), "atomic")
            rows.append((price, optimal_access, outcome["volume"], outcome["full_spread_bps"],
                         outcome["profit"] - price / 10000 * (optimal_access - base_h)))
        price_rows[alpha] = rows
    save_csv(out, "advance_access_grid", ["alpha", "reservation_price_bp", "chosen_H", "volume",
                                         "full_spread_bp", "profit_net_of_reservation"],
             ((alpha, *row) for alpha, rows in price_rows.items() for row in rows))

    def draw_access(plt):
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
        for alpha, style in zip(price_rows, ("-", "--", ":", "-.")):
            rows = price_rows[alpha]
            for index, (ax, ylabel) in enumerate(zip(axes, ("Chosen access H", "Volume", "Full spread (bp)")), 1):
                ax.plot(
                        [row[0] for row in rows],
                        [row[index] for row in rows],
                        color=KU_RED,
                        linestyle=style,
                        label=rf"$\alpha_A={Fraction(alpha).limit_denominator()}$",
                    )
                ax.set(xlabel="Reservation price (bp per security)", ylabel=ylabel)
                ax.grid(alpha=.18)
        axes[0].legend(frameon=False)
        return fig

    if price_rows:
        figure("advance_access", "Optimal securities reservation at H₀ = 25", draw_access)

        def draw_spread_mechanism(plt):
            crossings = spread_crossings(p, deferred, atomic, max_h)
            hs = np.unique(np.r_[
                np.linspace(0, max_h, 401),
                h_deferred,
                p.alpha_A * atomic["volume_unconstrained"],
                crossings,
            ])

            volume_gaps = []
            spread_gaps = []

            for h in hs:
                case = replace(p, H=float(h))
                d = solve(case, "deferred")
                a = solve(case, "atomic")

                volume_gaps.append(d["volume"] - a["volume"])
                spread_gaps.append(
                    a["full_spread_bps"] - d["full_spread_bps"]
                    if min(a["volume"], d["volume"]) > 0
                    else np.nan
                )

            own_cost_gap = (
                atomic["participant_cost_per_trade_bps"]
                - deferred["participant_cost_per_trade_bps"]
            ) / 10000

            volume_at_spread_tie = p.B * own_cost_gap

            fig, axes = plt.subplots(
                1, 2,
                figsize=(10, 3.8),
                layout="constrained",
            )

            axes[0].plot(
                hs, volume_gaps,
                color=KU_RED,
                label="Realised volume gap",
            )
            axes[0].axhline(
                volume_at_spread_tie,
                color=KU_GREY,
                linestyle="--",
                label="Gap at equal spreads",
            )

            axes[1].plot(hs, spread_gaps, color=KU_RED)
            axes[1].axhline(0, color=KU_GREY, linestyle="--")

            for crossing in crossings:
                axes[0].scatter(
                    crossing, volume_at_spread_tie,
                    color="black", s=30, zorder=4,
                )
                axes[1].scatter(
                    crossing, 0,
                    color="black", s=30, zorder=4,
                )
                axes[1].annotate(
                    f"H = {crossing:.2f}",
                    (crossing, 0),
                    xytext=(5, 10),
                    textcoords="offset points",
                    fontsize=11,
                )

            axes[0].set_ylabel(r"Volume gap $V_D^* - V_A^*$")
            axes[1].set_ylabel(r"Full spread gap $s_A^* - s_D^*$ (bp)")
            axes[0].legend(frameon=False)

            for ax in axes:
                ax.set_xlabel(r"Initial securities access $H$")
                ax.set_xlim(0, max_h)
                ax.grid(alpha=.18)

            return fig

        figure(
            "spread_crossing_mechanism",
            "Volume gaps and equal quoted spreads",
            draw_spread_mechanism,
        )

    def draw_combined_costs(plt):
        scales = np.unique(np.r_[
            np.linspace(0, 2, 201),
            deferred_cost / gross_cost if gross_cost else 1,
        ])

        cost_keys = ("r_MC", "r_MS", "r_PC", "r_PS")
        groups = [[], [], []]

        for scale in scales:
            scaled = replace(
                p,
                **{
                    key: getattr(p, key) * float(scale)
                    for key in cost_keys
                },
            )
            groups[0].append(solve(scaled, "atomic"))
            groups[1].append(solve(scaled, "deferred"))
            groups[2].append(deferred)

        fig, axes = plt.subplots(
            1, 3,
            figsize=(11, 3.7),
            layout="constrained",
        )

        styles = [
            (KU_RED, "-", "Atomic, scaled"),
            (KU_GREY, "--", "Deferred, scaled"),
            (KU_GREY, ":", "Deferred, fixed"),
        ]

        for rows, (colour, line, label) in zip(groups, styles):
            values = [
                [row["volume_unconstrained"] for row in rows],
                [
                    2 * row["half_spread_decomposition_u_bps"]
                    for row in rows
                ],
                [
                    (p.A - row["volume_unconstrained"]) / p.B * 10000
                    for row in rows
                ],
            ]

            for ax, ys in zip(axes, values):
                ax.plot(
                    scales, ys,
                    color=colour,
                    linestyle=line,
                    label=label,
                )

        if gross_cost:
            tie = deferred_cost / gross_cost
            if 0 <= tie <= 2:
                axes[0].axvline(
                    tie,
                    color="black",
                    linestyle="--",
                    linewidth=0.8,
                )
                axes[0].annotate(
                    rf"$\lambda = {tie:.2f}$",
                    xy=(tie, 0.28),
                    xycoords=("data", "axes fraction"),
                    xytext=(5, 0),
                    textcoords="offset points",
                    ha="left",
                    va="bottom",
                    fontsize=10,
                )

        for ax, ylabel in zip(
            axes,
            ("Preferred volume", "Full spread (bp)", "Effective cost (bp)"),
        ):
            ax.set(
                xlabel="Resource-cost multiplier",
                ylabel=ylabel,
            )
            ax.grid(alpha=.18)

        axes[0].legend(loc="lower left", frameon=False)
        return fig

    figure(
        "combined_resource_costs",
        "Common and atomic-only resource-cost scaling",
        draw_combined_costs,
    )

    auxiliary(p, config, out, figure, thresholds, gross_cost, deferred_cost)
    save_csv(out, "thresholds", ["analysis", "case", "value", "unit_or_interpretation"], thresholds)
    return figures


def auxiliary(p, config, out, figure, thresholds, gross_cost, deferred_cost):
    from model import load_parameters

    # Relative effective costs can vary separately for cash and securities.
    cash = (p.r_MC + p.r_PC) / 2
    securities = (p.r_MS + p.r_PS) / 2
    for component, weight in [("cash", cash), ("securities", securities)]:
        if weight:
            value = 1 - (gross_cost - deferred_cost) / weight
            thresholds.append(("component_cost", component, value,
                               "atomic multiplier at volume tie; negative means infeasible alone"))

    # Fixed-primitive alternatives; the elasticity grid below recalibrates separately.
    profiles = [
        ("Reference", p, p),
        ("No participant netting", replace(p, eta_P_D=0), p),
        ("Positive dealer cash cost", replace(p, r_MC=p.r_PC), replace(p, r_MC=p.r_PC)),
        ("Half atomic cash cost", p, replace(p, r_MC=p.r_MC/2, r_PC=p.r_PC/2)),
        ("Half atomic securities cost", p, replace(p, r_MS=p.r_MS/2, r_PS=p.r_PS/2)),
    ]
    profile_rows = []
    for label, d_params, a_params in profiles:
        d = solve(d_params, "deferred")
        a = solve(a_params, "atomic")
        gap = sum(a[key] - d[key] for key in
                  ("mm_direct_resource_cost_bps", "participant_cost_per_trade_bps"))
        profile_rows.append((label, d["volume_unconstrained"], a["volume_unconstrained"],
                             a["half_spread_decomposition_u_bps"] * 2,
                             d["half_spread_decomposition_u_bps"] * 2, gap,
                             a["critical_securities_access"]))
    save_csv(out, "alternative_profiles",
             ["profile", "desired_volume_D", "desired_volume_A", "desired_full_spread_A_bp",
              "desired_full_spread_D_bp", "signed_risk_benefit_at_volume_tie_bp", "H_atomic_at_kink"],
             profile_rows)

    # One-sided marginal effect of cash changes at the first competing limit.
    buffers = {}
    for h in (25, 75):
        case = replace(p, H=h, eta_P_D=0)
        for regime in REGIME_STYLE:
            unconstrained = solve(case, regime)
            for securities_buffer in (25, 75):
                cutoff = min(unconstrained["volume_unconstrained"],
                             unconstrained["mm_capacity"], 2 * securities_buffer) / 2
                thresholds.append(("participant_cash", f"{regime}; H={h}; S={securities_buffer}",
                                   cutoff, "cash units; further cash alone does not raise volume"))
                cash_grid = np.unique(np.r_[np.linspace(0, 100, 201), cutoff])
                buffers[h, regime, securities_buffer] = [(c, min(2 * c, 2 * cutoff)) for c in cash_grid]
    save_csv(out, "participant_buffer_grid", ["H", "regime", "participant_securities", "cash", "volume"],
             ((h, regime, s, c, v) for (h, regime, s), rows in buffers.items() for c, v in rows))

    def draw_buffers(plt):
        fig, axes = plt.subplots(
            1, 2, figsize=(10, 3.9), layout="constrained", sharey=True
        )

        for ax, h in zip(axes, (25, 75)):
            for (selected_h, regime, s), rows in buffers.items():
                if selected_h != h:
                    continue

                ax.plot(
                    *zip(*rows),
                    color=REGIME_STYLE[regime]["color"],
                    linestyle=":" if s == 25 else "-",
                    zorder=3 if s == 25 else 2,
                    label=f"{regime.title()}, securities = {s}",
                )

            ax.set(
                title=f"Market-maker securities buffer: H = {h}",
                xlabel="Participant cash buffer",
            )
            ax.grid(alpha=0.18)

        axes[0].set_ylabel("Realised volume")
        axes[0].legend(frameon=False)
        return fig

    figure("participant_buffer_thresholds", "Continuous participant cash and securities constraints", draw_buffers)

    # Reference-preserving demand calibration is separate from fixed-primitive scenarios.
    demand = config["demand"]
    if demand["mode"] != "reference":
        return
    volume_ref = demand["reference_volume"]
    half_ref = demand["reference_full_spread_bps"] / 20000
    cm = solve(p, "deferred")["mm_direct_resource_cost_bps"] / 10000
    cp = solve(p, "deferred")["participant_cost_per_trade_bps"] / 10000
    minimum = (half_ref + cp) / (half_ref - cm)
    thresholds.append(("calibration", "minimum reference elasticity", minimum,
                       "gamma=0 at boundary; admissible strictly above"))
    elast = np.unique(np.r_[np.linspace(minimum + .0001, max(2.25, minimum + .25), 181),
                            config["sweeps"].get("reference_elasticities", []),
                            demand.get("reference_elasticity", p.B * (half_ref + cp) / volume_ref)])
    rows = []
    for e in elast[elast > minimum]:
        candidate = load_parameters({**config, "demand": {**demand, "reference_elasticity": float(e)}})
        d = solve(candidate, "deferred")
        a = solve(candidate, "atomic")
        rows.append((e, candidate.gamma, a["volume_unconstrained"] - d["volume_unconstrained"],
                     20000 * ((d["volume_unconstrained"] - a["volume_unconstrained"]) / candidate.B
                                - (a["participant_cost_per_trade_bps"] - d["participant_cost_per_trade_bps"]) / 10000),
                     a["critical_securities_access"]))
    save_csv(out, "elasticity_grid", ["reference_elasticity", "gamma", "desired_volume_gap",
                                     "unconstrained_full_spread_gap_bp", "H_atomic_at_capacity_kink"], rows)

    def draw_elasticity(plt):
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.7), layout="constrained")
        for ax, index, ylabel in zip(axes, (2, 3, 4),
                                    ("Preferred volume gap", "Full spread gap (bp)", r"Required initial buffer $H$")):
            ax.plot([r[0] for r in rows], [r[index] for r in rows], color=KU_RED)
            ax.axvline(minimum, color=KU_GREY, linestyle="--", linewidth=1)
            ax.set(xlabel="Reference elasticity magnitude", ylabel=ylabel)
            ax.grid(alpha=.18)
        return fig

    figure("elasticity_thresholds", "Reference-preserving elasticity and capacity thresholds", draw_elasticity)
