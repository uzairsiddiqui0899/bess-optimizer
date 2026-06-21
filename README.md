# BESS Optimizer

Optimization of Battery Energy Storage System (BESS) dispatch and revenue stacking across European electricity markets (Day-Ahead, aFRR, FCR).

## Goals
- Phase 1: Excel/VBA baseline for day-ahead arbitrage
- Phase 2: Python port of the baseline (pandas)
- Phase 3: MILP optimization model in Pyomo with HiGHS solver
- Phase 4: Multi-market revenue stacking (DA + balancing)
- Phase 5: Power BI dashboard
- Phase 6: Tests, documentation, polish

## Stack
Python 3.12 · pandas · Pyomo · HiGHS · Excel/VBA · Power BI · Git

## Status
🚧 Work in progress — Phase 0 complete (setup).

------------------------------------------------

## Phase 1 Deep Dive: Why Solar-Charging Logic Matters

The Excel baseline includes two dispatch sheets to demonstrate a key modelling pitfall in hybrid Solar+BESS systems — how a battery decides
*when* to charge from solar versus sell it directly.

### Scenario comparison

| Scenario | Net Profit (€/year) | Incremental Battery Value |
|---|---|---|
| Battery-only (grid arbitrage, no solar) | €1,549,028.58 | — |
| Solar-only (sold directly, no battery) | €11,185,604.77 | — |
| Solar + Battery — **v1: price-gated solar charging** | €12,734,633.35 | €1,549,028.58 |
| Solar + Battery — **v2: unconditional solar charging** | €11,413,240.70 | €227,635.93 |

### v1 — Solar charging gated by the same price threshold as grid charging

In the first version, solar only charged the battery when the current price was *also* below average — the same condition used for grid
charging:

```excel
Solar_to_Battery_MW = IF(price < avg_price, MIN(Solar_MW, Charge_Limit), 0)
```

This produced an incremental battery value **identical, to the cent**, to the grid-only arbitrage baseline (€1,549,028.58). This is not a coincidence — it's a mathematical artefact. Because the total MWh charged in any hour is capped by the same physical limit regardless of
source, solar simply *substituted* for grid purchases MWh-for-MWh, at the same price, in the same hour. The revenue "lost" from not selling
solar immediately exactly cancelled the cost "saved" from not buying that energy from the grid. Net effect: solar contributed nothing extra
beyond what grid-only arbitrage already captured.

**Lesson:** gating solar charging on the same threshold as grid
charging defeats the purpose of having solar at all — it makes the
battery blind to the fact that solar energy is *free*, not merely
*cheap*.

### v2 — Solar charging unconditional on price

Removing the price gate so solar always charges the battery whenever
there's available capacity:

```excel
Solar_to_Battery_MW = MIN(Solar_MW, Charge_Limit)
```

This produced a genuine incremental battery value of **€227,635.93** — the model now actually captures value from time-shifting solar to
higher-priced hours, rather than cancelling itself out.

**However**, this came with a tradeoff: annual equivalent full cycles rose to **~654 cycles/year**, well above typical real-world BESS arbitrage operation (200–400 cycles/year). The model now charges the battery from solar in *every* sunny hour, including hours with only a marginal amount of solar generation or where the price is already high enough that selling immediately would clearly be better — because a static average-price rule has no way to compare "now" against "every future hour for the rest of the year."

### Why this motivates a MILP approach (Phase 3)

Both heuristics fail in opposite directions:
- v1 under-values solar (treats it as just another cheap source, gated by the same rule as grid)
- v2 over-cycles the battery (treats solar as always worth storing, ignoring whether selling immediately is better)

Neither a single threshold rule nor a more complex set of if/then rules can resolve this correctly, because the right decision in any given
hour depends on comparing that hour's price against *every other hour* in the planning horizon — something a static rule structurally cannot do.

This is precisely the problem a **Pyomo MILP formulation** solves: by treating degradation cost, solar availability, and price as terms in a
single objective function optimized across the full time horizon simultaneously, the optimizer finds the schedule that correctly weighs
"store now" against "sell now" for every hour, with perfect foresight — removing the need for any heuristic threshold at all.
