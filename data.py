# Functions to load and transform data
import os

import numpy as np
import pandas as pd


# Constants
kW_to_gW = 1_000_000
FURNACE_FAN = 0.67  # Fan electricity usage


FURNACE_INDEX = 0
ELECTRIC_INDEX = 1
CCASHP_INDEX = 2
GSHP_INDEX = 3
heating_types = ["Furnace", "Electric", "ccASHP", "GSHP"]
# Figures for 2023 from Figure 4 https://www.cer-rec.gc.ca/en/data-analysis/energy-markets/market-snapshots/2026/market-snapshot-canadas-heat-pump-market-has-grown-nearly-sixfold-since-2000.html
# Furnace is Nat Gas + Oil + Wood + Other: 4,242,306 - concern here is electrical usage which for these is mostly running a fan etc; Natural Gas is by far the most dominant
# I cannot find figures separating Ground Source from Air Source. Assuming GSHP is heat pumps in Ontario pre-2020, approx 50k.
heating_types_defaults = [4242, 1438, 163, 50]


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


def load_ashp_data(filename):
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
    result["Resistance (kW)"] = result["Backup Capacity (BTU)"] / 3412
    result["Combined kWh"] = result["Heat Pump (kW)"] + result["Resistance (kW)"]
    return result


def load_electric_resistance_data(filename):
    df = pd.read_csv(filename)

    min_temp = int(np.ceil(df["Temperature"].min()))
    max_temp = int(np.floor(df["Temperature"].max()))
    actual_temps = np.arange(min_temp, max_temp + 1, 1)

    # Index by Temperature so interpolation is done vs. Temperature
    df = df.set_index("Temperature").sort_index()

    full_index = df.index.union(actual_temps)
    interpolated = (
        df.reindex(full_index)
        .interpolate(method="index")  # linear interpolation vs. Temperature
        .reindex(actual_temps)
    )

    interpolated.index.name = "Actual Temp"  # Consistent with others
    return interpolated.reset_index()


def ashp_electric_usage_by_temperature(design_temp, actual_temp, ashp_data):
    # Pessimistic Ceiling: Electric backup running 100% at local size (10 or 15 kW) when below minimum in data
    min_temp = min(ashp_data["Actual Temp"])

    if actual_temp < min_temp:
        return ashp_data.query("`Design Temp` == @design_temp")[
            "Resistance Size (kW)"
        ].iloc[0]
    return ashp_data.query(
        "`Design Temp` == @design_temp & `Actual Temp` == @actual_temp"
    )["Combined kWh"].iloc[0]


def gshp_electric_usage_by_temperature(design_temp, actual_temp, gshp_data):
    # Ceiling: Electric backup running 5kWh when below minimium in data
    min_temp = min(gshp_data["Actual Temp"])

    if actual_temp < min_temp:
        return 5
    return gshp_data.query(
        "`Design Temp` == @design_temp & `Actual Temp` == @actual_temp"
    )["Combined kWh"].iloc[0]


def resistance_electric_usage_by_temperature(actual_temp, resistance_data):
    min_temp = min(resistance_data["Actual Temp"])
    if actual_temp < min_temp:
        return resistance_data[resistance_data["Actual Temp"] == min_temp].iloc[0]
    return resistance_data.query("`Actual Temp` == @actual_temp")[
        "Electric Heat (kWh)"
    ].iloc[0]


# Regional Assumptions Data
def load_regions_data(filename):
    regions = pd.read_csv(filename)
    return regions


def compute_combined_scenario_relative_to_design_temp(
    temp_relative_to_design_temp,
    regions_data,
    ashp_data,
    gshp_data,
    resistance_data,
    heating_mix,
):
    total_systems = sum(heating_mix) * 1000
    heating_proportion = [x * 1000 / total_systems for x in heating_mix]

    # The electricity usage of a single home in the region with the given heating type
    furnace_usage = regions_data["Design Temp (5 degrees)"].apply(
        lambda _: FURNACE_FAN
    )  # Keeps index consistent
    ashp_usage = regions_data["Design Temp (5 degrees)"].apply(
        lambda design_temp: ashp_electric_usage_by_temperature(
            design_temp, design_temp + temp_relative_to_design_temp, ashp_data
        )
    )
    gshp_usage = regions_data["Design Temp (5 degrees)"].apply(
        lambda design_temp: gshp_electric_usage_by_temperature(
            design_temp, design_temp + temp_relative_to_design_temp, gshp_data
        )
    )
    resistance_usage = regions_data["Design Temp (5 degrees)"].apply(
        lambda design_temp: (
            resistance_electric_usage_by_temperature(
                design_temp + temp_relative_to_design_temp, resistance_data
            )
            * 0.9
        )
    )

    usage = pd.DataFrame(
        {
            "Name": regions_data["Name"],
            "Percentage": regions_data["Percentage"],
            "Furnace": furnace_usage,
            "ASHP": ashp_usage,
            "GSHP": gshp_usage,
            "Electric": resistance_usage,
        }
    )

    usage["Total Furnace (GW)"] = (
        usage["Furnace"]
        * heating_proportion[FURNACE_INDEX]
        * total_systems
        * usage["Percentage"]
    ) / kW_to_gW
    usage["Total ASHP (GW)"] = (
        usage["ASHP"]
        * heating_proportion[CCASHP_INDEX]
        * total_systems
        * usage["Percentage"]
    ) / kW_to_gW
    usage["Total GSHP (GW)"] = (
        usage["GSHP"]
        * heating_proportion[GSHP_INDEX]
        * total_systems
        * usage["Percentage"]
    ) / kW_to_gW
    usage["Total Electric (GW)"] = (
        usage["Electric"]
        * heating_proportion[ELECTRIC_INDEX]
        * total_systems
        * usage["Percentage"]
    ) / kW_to_gW
    usage["Total Heating Usage (GW)"] = (
        usage["Total Electric (GW)"]
        + usage["Total GSHP (GW)"]
        + usage["Total ASHP (GW)"]
        + usage["Total Furnace (GW)"]
    )
    return usage


def compute_scenario_relative_to_design_temp(
    temp_relative_to_design_temp, regions_data, ashp_data
):
    total_single_detached_households = 3751515
    average_home = regions_data["Design Temp (5 degrees)"].apply(
        lambda x: ashp_electric_usage_by_temperature(
            x, x + temp_relative_to_design_temp, ashp_data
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
            "Total Heating Usage (GW)": total,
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


def load_dashboard_data(ashp_file, regions_file, electric_file, gshp_file):
    ashp = load_ashp_data(ashp_file)
    regions = load_regions_data(regions_file)
    electric = load_electric_resistance_data(electric_file)
    gshp = load_gshp_data(gshp_file)
    return ashp, regions, electric, gshp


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
