import dash_mantine_components as dmc
from dash import Dash, dash, html

from figures import make_layout

dash._dash_renderer._set_react_version("19.2.4")
dmc.add_figure_templates(default="mantine_light")
app = Dash(
        __name__,
        title="Ontario Residential Heating Electricity Demand",
    )
server = app.server  # required by gunicorn/Plotly Cloud

app.layout = make_layout() # html.Div("Hello")

if __name__ == "__main__":
    app.run(debug=True)
