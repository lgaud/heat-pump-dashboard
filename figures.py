import dash_mantine_components as dmc
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from components import card, kpi
from data import (
    compute_combined_scenario_relative_to_design_temp,
    load_dashboard_data,
    load_hourly_demand_data,
    load_weather_data,
    heating_types,
    heating_types_defaults,
)

num_heating_types = len(heating_types)


def power_weather_figure(demand, weather):
    fig = px.line(weather, x="Date/Time (LST)", y="Temp (°C)", color="Station Name")
    fig.add_trace(
        go.Scatter(
            x=demand["Date"],
            y=demand["Ontario Demand"],
            name="Demand",
            yaxis="y2",
            fill="tonexty",
            line={"color": "#AAAADD"},
            fillcolor="#CCCCEEBB",
        )
    )

    fig.update_layout(
        xaxis=dict(title="Date/Time (LST)"),
        yaxis=dict(title="Temp (°C)", range=[-35, 15]),
        yaxis2=dict(
            title="Ontario Demand", overlaying="y", side="right", range=[0, 25000]
        ),
    )

    return fig


def make_layout():
    data_folder = "data/"

    # Demand Data + Figure
    hourly_demand = load_hourly_demand_data(
        data_folder + "IESO Hourly Demand/PUB_Demand_2025.csv"
    )

    upper_range = 25000
    # https://plotly.com/blog/load-duration-curve-guide/
    fig = px.ecdf(
        hourly_demand,
        y="Ontario Demand",
        ecdfmode="reversed",
        ecdfnorm=None,
        title="IESO Hourly Demand Load Duration Curve",
    )
    fig.update_yaxes(range=[0, upper_range])

    january_2026_demand = load_hourly_demand_data(
        data_folder + "IESO Hourly Demand/PUB_Demand_2026_v297.csv"
    ).query("Month == 1")
    january_2026_weather = load_weather_data(data_folder + "weather")

    # Heat Pump Data + Figure
    heat_pump, regions, electric, gshp = load_dashboard_data(
        data_folder + "heating_systems/HeatPumpEnergyUsage.csv",
        data_folder + "heating_systems/Regions.csv",
        data_folder + "heating_systems/ElectricResistanceData.csv",
        data_folder + "heating_systems/GroundSourceHeatPumpData.csv",
    )

    heat_pump_fig = px.line(
        heat_pump, y="Combined kWh", x="Actual Temp", color="Design Temp"
    )

    total_households_default = (
        3_751_515  # 2021 Census - single detached, attached, and row housing households
    )

    total_heating_types = sum(heating_types_defaults)
    heating_types_cumulative = [0, 73, 96, 99, 100]

    scenario_controls = dmc.Group(
        [
            dmc.Stack(
                [
                    dmc.Text("Temperature Relative to Local Design Temperature"),
                    dmc.Slider(
                        id="temp-slider",
                        min=-10,
                        max=5,
                        step=1,
                        value=0,
                        marks=[
                            {"value": 5, "label": 5},
                            {"value": 0, "label": 0},
                            {"value": -5, "label": -5},
                            {"value": -10, "label": -10},
                        ],
                    ),
                ]
            ),
            html.Div(
                [
                    html.Label(
                        f"Total Households (Default: {total_households_default})",
                        style={"display": "inline-block"},
                    ),
                    dmc.NumberInput(
                        id="total_households",
                        min=0,
                        step=1,
                        value=total_households_default,
                    ),
                ],
                style={"marginBottom": "6px"},
            ),
            dmc.Stack(
                [
                    dcc.RangeSlider(
                        id="heating_mix",
                        min=0,
                        max=100,
                        value=heating_types_cumulative,
                        allowCross=False,
                        pushable=True,
                        updatemode="mouseup",
                        tooltip="${value}",
                    ),
                    dmc.ProgressRoot(
                        id="result",
                        size=30,
                        radius="md",
                        mt="xl",
                    ),
                    html.Div(id="heating-tooltips")
                ],
                p="md",
                w=800,
            ),
        ],
        style={"--Dash-Fill-Interactive-Strong": "var(--mantine-primary-color-filled)"},
        gap=22,
        p="xl",
    )

    historic_tab = dmc.AppShell(
        [
            dmc.AppShellMain(
                [
                    dmc.Stack(
                        [
                            html.H1(
                                children="Ontario Historic Usage",
                                style={"textAlign": "center"},
                            ),
                            card(
                                "2025 Demand Graph",
                                dcc.Graph(id="demand-graph", figure=fig),
                            ),
                            # dcc.Dropdown(hourly_demand.Hour.unique(), '1', id='dropdown-selection'),
                            # scenario_zone("id", "Ottawa", 1000000, -24, -31)
                            card(
                                "Temperature vs Power usage, January 2026",
                                dcc.Graph(
                                    id="temp-power-graph",
                                    figure=power_weather_figure(
                                        january_2026_demand, january_2026_weather
                                    ),
                                ),
                            ),
                            card(
                                "Heat Pump Performance By Temperature",
                                dcc.Graph(id="heat-pump-graph", figure=heat_pump_fig),
                            ),
                        ],
                        gap=10,
                        className="main",
                    )
                ]
            )
        ],
        id="shell",
    )

    relative_tab = dmc.AppShell(
        [
            dmc.AppShellMain(
                [
                    dmc.Stack(
                        [
                            html.H1(
                                children="Residential Heating Electricity Demand Relative to Design Temperature",
                                style={"textAlign": "center"},
                            ),
                            html.Div(id="kpis", className="kpi-row"),
                            card("Usage By Region", dcc.Graph(id="usage-graph")),
                        ],
                        gap=10,
                        className="main",
                    )
                ]
            ),
            dmc.AppShellFooter(scenario_controls),
        ]
    )

    tabs = dmc.Tabs(
        [
            dmc.TabsList(
                [
                    dmc.TabsTab("Relative to Design Temperature", value="hp"),
                    dmc.TabsTab("Historic Demand", value="history"),
                ]
            ),
            dmc.TabsPanel(
                [relative_tab],
                value="hp",
            ),
            dmc.TabsPanel(
                [historic_tab],
                value="history",
            ),
        ],
        value="hp",
    )

    colors = ["blue", "orange", "grape", "teal", "red"]

    @callback(
        Output("heating_mix", "value"),
        Output("result", "children"),
        Output("heating-tooltips", "children"),
        Input("heating_mix", "value"),
    )
    def update_heating_mix(cumulative_percentages):
        # Keep the endpoints fixed
        cumulative_percentages = [0, *cumulative_percentages[1:-1], 100]
        percentages = [cumulative_percentages[i + 1] - cumulative_percentages[i] for i in range(len(heating_types))]

        sections = [
            dmc.ProgressSection(
                dmc.ProgressLabel(
                    f"{heating_types[i]} {percentages[i]}%"
                ),
                id=f"progress-section-{i}",
                value=percentages[i],
                color=colors[i],
            )
            for i in range(len(heating_types))
        ]

        tooltips =  [dmc.Tooltip(
            target=f"#progress-section-{i}",
            label=f"{heating_types[i]} {percentages[i]}%",
        ) for i in range(len(heating_types))]
        return cumulative_percentages, sections, tooltips

    @callback(
        Output("usage-graph", "figure"),
        Output("kpis", "children"),
        Input("temp-slider", "value"),
        Input("heating_mix", "value"),
    )
    def update_graphs(relative_temperature, cumulative_percentages):

        heating_mix = []
        for i in range(len(cumulative_percentages) - 1):
            heating_mix.append(
                (cumulative_percentages[i + 1] - cumulative_percentages[i])
                / 100
                * total_heating_types
            )

        scenario = compute_combined_scenario_relative_to_design_temp(
            relative_temperature, regions, heat_pump, gshp, electric, heating_mix
        )

        usage = px.bar(
            scenario, y="Total Heating Usage (GW)", x="Name", orientation="v"
        )
        kpis = [
            kpi(
                "Total Heating Usage",
                np.ceil(scenario["Total Heating Usage (GW)"].sum()),
                "Total Heating Usage (GW)",
                "tabler:chart-arrows-vertical",
            ),
            kpi(
                "2025 Peak",
                hourly_demand["Ontario Demand"].max() / 1000,
                "2025 Peak (GW)",
                "tabler:sun",
            ),
            kpi(
                "2025 Winter Peak",
                hourly_demand[hourly_demand["Month"].isin([1, 2, 12])]["Ontario Demand"].max() / 1000,
                "2025 Peak (GW)",
                "tabler:snowflake",
            ),
            kpi(
                "Percentage used for heat",
                f"{(scenario["Total Heating Usage (GW)"].sum() / (hourly_demand["Ontario Demand"].max() /1000)) * 100:10.1f}%",
                "Percentage of 2025 Peak Load Used for heat",
                "tabler:flame",
            ),
        ]
        return usage, kpis

    return dmc.MantineProvider(tabs)
