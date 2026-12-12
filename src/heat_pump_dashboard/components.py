# Reusable visual components and layouts

import dash_mantine_components as dmc
from dash_iconify import DashIconify


def card(title, body, hint=None, right=None, hint_id=None, **kwargs):
    hint_el = dmc.Text(
        hint, className="card-hint", **({"id": hint_id} if hint_id else {})
    )
    head = dmc.Group(
        [dmc.Stack([dmc.Text(title, className="card-title"), hint_el], gap=2), right],
        justify="space-between",
        align="flex-start",
        className="card-head",
    )
    return dmc.Paper([head, body], className="card", **kwargs)


def kpi(label, value, sub, icon, tone=None):
    return dmc.Paper(
        [
            dmc.Group(
                [
                    DashIconify(icon=icon, width=16, className="kpi-icon"),
                    dmc.Text(label, className="kpi-label"),
                ],
                gap=6,
            ),
            dmc.Text(value, className=f"kpi-value {tone or ''}"),
            dmc.Text(sub, className="kpi-sub"),
        ],
        className="kpi",
    )
