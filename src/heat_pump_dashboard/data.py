# Functions to load and transform data
import os

import numpy as np
import pandas as pd

# Constants
kW_to_gW = 1_000_000
FURNACE_FAN = 0.67  # Fan electricity usage

# Heat Pump Performance Data


def interpolate_actual_temp(df):
    # Integer Actual Temp values covering the observed range
    min_temp = int(np.ceil(df["Actual Temp"].min()))
    max_temp = int(np.floor(df["Actual Temp"].max()))
    actual_temps = np.arange(min_temp, max_temp + 1, 1, dtype=int)

    frames = []
    for design_temp, group in df.groupby("Design Temp"):
        group = group.set_index("Actual Temp").sort_index()

        # Use existing points as anchors, interpolate over the Actual Temp axis,
        # then keep only integer-degree rows.
        full_index = group.index.union(actual_temps)
        interpolated = (
            group.reindex(full_index)
            .interpolate(method="index")  # linear interpolation vs. Actual Temp
            .reindex(actual_temps)
        )

        interpolated.index.name = "Actual Temp"
        interpolated["Design Temp"] = design_temp
        frames.append(interpolated.reset_index())

    result = pd.concat(frames, ignore_index=True)

    # Restore column order
    cols = ["Design Temp", "Actual Temp"] + [
        c for c in df.columns if c not in ("Design Temp", "Actual Temp")
    ]
    result = result[cols]
    return result


def load_heat_pump_data(filename):
    df = pd.read_csv(filename)
    result = interpolate_actual_temp(df)
    result["Combined kWh"] = (
        result["Heat Pump (kW)"] * result["Heat Pump Runtime Percentage"]
        + result["Resistance Size (kW)"] * result["Resistance Runtime Percentage"]
    )
    # Sort for readability
    return result.sort_values(
        ["Design Temp", "Actual Temp"], ascending=False
    ).reset_index(drop=True)


def load_gshp_data(filename):
    df = pd.read_csv(filename)
    result = interpolate_actual_temp(df)
    result["Combined kWh"] = result["Heat Pump (kW)"] + result["Resistance (kW)"]
    return result


def load_electric_resistance_data(filename):
    return pd.read_csv(filename)


def lookup_usage_by_temperature(design_temp, actual_temp, heat_pump_data):
    # Pessimistic Ceiling: Electric backup running 100% when below -30 regardless of design temp
    if actual_temp < -30:
        return heat_pump_data.query("`Design Temp` == @design_temp")[
            "Resistance Size (kW)"
        ].iloc[0]
    return heat_pump_data.query(
        "`Design Temp` == @design_temp & `Actual Temp` == @actual_temp"
    )["Combined kWh"].iloc[0]


# Regional Assumptions Data
def load_regions_data(filename):
    regions = pd.read_csv(filename)
    return regions


def compute_scenario_relative_to_design_temp(
    temp_relative_to_design_temp, regions_data, heat_pump_data
):
    total_single_detached_households = 3751515
    average_home = regions_data["Design Temp (5 degrees)"].apply(
        lambda x: lookup_usage_by_temperature(
            x, x + temp_relative_to_design_temp, heat_pump_data
        )
    )
    total = (
        total_single_detached_households
        * regions_data["Percentage"]
        * average_home
        / kW_to_gW
    )
    return pd.DataFrame(
        {
            "Name": regions_data["Name"],
            "Average Home (kW)": average_home,
            "Total Usage (GW)": total,
        }
    )


def load_weather_data(directory_name):
    weather_cols = [
        "Longitude (x)",
        "Latitude (y)",
        "Station Name",
        "Climate ID",
        "Date/Time (LST)",
        "Year",
        "Month",
        "Day",
        "Time (LST)",
        "Temp (°C)",
        "Wind Chill",
    ]

    weather_files = os.listdir(directory_name)
    dfs = []
    for f in weather_files:
        dfs.append(pd.read_csv(directory_name + "/" + f, usecols=weather_cols))

    return pd.concat(dfs)


def load_dashboard_data(heat_pump_file, regions_file):
    heat_pump = load_heat_pump_data(heat_pump_file)
    regions = load_regions_data(regions_file)

    return heat_pump, regions


def load_hourly_demand_data(filename):
    hourly_demand = pd.read_csv(filename, skiprows=3)

    hourly_demand["Date"] = pd.to_datetime(hourly_demand["Date"])
    # Add hour to datetime
    hourly_demand["Date"] = hourly_demand["Date"] + pd.to_timedelta(
        hourly_demand["Hour"] - 1, unit="h"
    )
    hourly_demand["Day"] = hourly_demand["Date"].dt.day
    hourly_demand["Month"] = hourly_demand["Date"].dt.month
    hourly_demand["Quarter"] = hourly_demand["Date"].dt.quarter
    hourly_demand["Rank"] = hourly_demand["Ontario Demand"].rank(
        ascending=False, method="first"
    )
    return hourly_demand


def heat_model(region_data, weather_data, heat_pump, gshp, resistance, heating_types):
    # Link the regions to weather to heating type distribution
    pass
