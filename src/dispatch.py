import pandas as pd


def simulate_dispatch_solar(da_price, solar_mw, power_mw, soc_max, soc_min,
                              soc_initial, eta_charge, eta_discharge,
                              degradation_cost, avg_price):
    """
    Simulate hour-by-hour BESS dispatch with solar-priority charging.

    Solar charges the battery first (unconditional on price), with any
    leftover solar sold directly to the grid. Remaining battery capacity
    can be charged from the grid only when price is below average.
    Discharge happens whenever price is above average and the battery
    has stored energy.

    Parameters
    ----------
    da_price : pd.Series
        Hourly day-ahead price, €/MWh.
    solar_mw : pd.Series
        Hourly solar generation, MW.
    power_mw : float
        Battery power rating, MW.
    soc_max, soc_min : float
        Battery energy capacity limits, MWh.
    soc_initial : float
        Starting state of charge, MWh.
    eta_charge, eta_discharge : float
        One-way efficiencies (sqrt of round-trip efficiency).
    degradation_cost : float
        Cost per MWh cycled through the battery, €/MWh.
    avg_price : float
        Price threshold used for grid charge/discharge decisions, €/MWh.

    Returns
    -------
    pd.DataFrame
        One row per hour, with charge, discharge, SOC, revenue, and cost.
    """
    n_hours = len(da_price)

    charge = []
    discharge = []
    soc = []
    revenue = []
    cost = []

    for i in range(n_hours):
        price = da_price[i]

        if i == 0:
            prev_soc = soc_initial
        else:
            prev_soc = soc[i - 1]

        charge_mw = min(power_mw, (soc_max - prev_soc) / eta_charge)

        if price > avg_price and prev_soc > soc_min:
            discharge_mw = min(power_mw, prev_soc * eta_discharge)
        else:
            discharge_mw = 0

        solar_battery = min(charge_mw, solar_mw[i])
        solar_grid = solar_mw[i] - solar_battery

        if price < avg_price:
            grid_battery = charge_mw - solar_battery
        else:
            grid_battery = 0

        new_soc = prev_soc + (solar_battery + grid_battery) * eta_charge - discharge_mw / eta_discharge

        hour_revenue = solar_grid * price + discharge_mw * price
        hour_cost = grid_battery * price + (solar_battery + grid_battery + discharge_mw) * degradation_cost

        charge.append(charge_mw)
        discharge.append(discharge_mw)
        soc.append(new_soc)
        revenue.append(hour_revenue)
        cost.append(hour_cost)

    return pd.DataFrame({
        "hour": range(1, n_hours + 1),
        "da_price": da_price,
        "solar_mw": solar_mw,
        "charge_mw": charge,
        "discharge_mw": discharge,
        "soc_mwh": soc,
        "revenue": revenue,
        "cost": cost,
    })