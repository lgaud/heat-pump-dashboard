import dash_mantine_components as dmc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, callback, ctx, dash, dcc, html, no_update

from .components import card, kpi
from .data import (
    compute_scenario_relative_to_design_temp,
    load_dashboard_data,
    load_hourly_demand_data,
    load_weather_data,
)

# Global setup

def setup():
    dash._dash_renderer._set_react_version("19.2.4")
    dmc.add_figure_templates(default="mantine_light")
    app = Dash(
        __name__,
        title="Ontario Heat Pump Demand",
    )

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
    heat_pump, regions = load_dashboard_data(
        data_folder + "heating_systems/HeatPumpEnergyUsage.csv",
        data_folder + "/heating_systems/Regions.csv",
    )

    heat_pump_fig = px.line(
        heat_pump, y="Combined kWh", x="Actual Temp", color="Design Temp"
    )

    heating_types = ["Furnace", "Resistance Electric", "ccASHP", "GSHP"]
    # Figures for 2023 from Figure 4 https://www.cer-rec.gc.ca/en/data-analysis/energy-markets/market-snapshots/2026/market-snapshot-canadas-heat-pump-market-has-grown-nearly-sixfold-since-2000.html
    # Furnace is Nat Gas + Oil + Wood + Other: 4,242,306 - concern here is electrical usage which for these is mostly running a fan etc; Natural Gas is by far the most dominant
    # I cannot find figures separating Ground Source from Air Source. Assuming GSHP is heat pumps in Ontario pre-2020, approx 50k.
    heating_types_defaults = [4242, 1438, 163, 50]
    num_heating_types = len(heating_types)

    heating_inputs = [
        html.Div(
            [
                html.Label(label, style={"width": "30px", "display": "inline-block"}),
                dmc.NumberInput(
                    id={"type": "heating-types", "index": i},
                    min=0,
                    max=100,
                    step=1,
                    value=heating_types_defaults[i],
                ),
            ],
            style={"marginBottom": "6px"},
        )
        for i, label in enumerate(heating_types)
    ]

    sidebar = dmc.Stack(
        [
            html.H1(
                children="Scenario", style={"textAlign": "center", "color": "white"}
            ),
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
            dmc.Text("Heating System in use on a cold day"),
            *heating_inputs,
        ],
        gap=22,
        className="sidebar-inner",
    )

    main = dmc.Tabs(
        [
            dmc.TabsList(
                [
                    dmc.TabsTab("100% Heat Pump", value="hp"),
                    dmc.TabsTab("Historic Demand", value="history"),
                ]
            ),
            dmc.TabsPanel(
                [
                    dmc.Stack(
                        [
                            html.H1(
                                children="Ontario Heat Pump Demand",
                                style={"textAlign": "center"},
                            ),
                            html.Div(id="kpis", className="kpi-row"),
                            card("Usage By Region", dcc.Graph(id="usage-graph")),
                        ],
                        gap=10,
                        className="main",
                    )
                ],
                value="hp",
            ),
            dmc.TabsPanel(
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
                ],
                value="history",
            ),
        ],
        value="hp",
    )

    # Requires Dash 2.17.0 or later
    app.layout = dmc.MantineProvider(
        dmc.AppShell(
            [dmc.AppShellNavbar(sidebar, className="sidebar"), dmc.AppShellMain(main)],
            navbar={"width": 300, "breakpoint": "sm", "collapsed": {"mobile": True}},
            id="shell",
            padding=0,
        )
    )

    @callback(
        Output("usage-graph", "figure"),
        Output("kpis", "children"),
        Input("temp-slider", "value"),
        [
            Input({"type": "heating-types", "index": i}, "value")
            for i in range(num_heating_types)
        ],
    )
    def update_graphs(relative_temperature, *heating_type_proportions):
        total_heating_types = sum(heating_type_proportions)
        heating_proportions = [
            x / total_heating_types for x in heating_type_proportions
        ]

        scenario = compute_scenario_relative_to_design_temp(
            relative_temperature, regions, heat_pump
        )
        usage = px.bar(scenario, y="Total Usage (GW)", x="Name", orientation="v")
        kpis = [
            kpi(
                "Total Usage",
                np.ceil(scenario["Total Usage (GW)"].sum()),
                "Total Usage (GW)",
                "tabler:chart-arrows-vertical",
            ),
        ]
        return usage, kpis

    return app


def main() -> None:
    app = setup()
    app.run(debug=True)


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
