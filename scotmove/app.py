#!/usr/bin/env python3
"""ScotMove Calculator – Scottish property move cost & equity planner."""

from __future__ import annotations

import dash
from dash import dcc, html, Input, Output
import plotly.graph_objects as go

# ── Scottish property cost calculations ───────────────────────────────────────


def calc_lbtt(price: float) -> float:
    """Land and Buildings Transaction Tax (Scotland, residential 2024/25)."""
    bands = [
        (145_000, 0.00),
        (250_000, 0.02),
        (325_000, 0.05),
        (750_000, 0.10),
    ]
    tax, prev = 0.0, 0
    for ceiling, rate in bands:
        if price <= prev:
            break
        tax += (min(price, ceiling) - prev) * rate
        prev = ceiling
    if price > 750_000:
        tax += (price - 750_000) * 0.12
    return round(tax)


def calc_selling_legal(sale_price: float) -> float:
    return round(600 + 0.0024 * sale_price)


def calc_estate_agent(sale_price: float) -> float:
    return round(sale_price * 0.012)


BUYING_LEGAL = 1_200
HOME_REPORT = 400

LTV_SCENARIOS = {60: 4.3, 75: 4.6, 85: 4.9, 90: 5.4, 95: 5.8}


def monthly_repayment(principal: float, annual_pct: float, years: int) -> float:
    r = annual_pct / 100 / 12
    n = years * 12
    if r == 0:
        return principal / n
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)


# ── Formatting ────────────────────────────────────────────────────────────────


def fmt(v: float) -> str:
    return f"£{abs(v):,.0f}"


def kpi_card(label: str, value: float, css_cls: str) -> html.Div:
    return html.Div(
        [
            html.Span(label, className="kpi-label"),
            html.Div(fmt(value), className="kpi-value"),
        ],
        className=f"kpi {css_cls}",
    )


# ── App ───────────────────────────────────────────────────────────────────────

app = dash.Dash(__name__, title="ScotMove Calculator")
server = app.server  # Gunicorn / Railway / Render entry-point

app.layout = html.Div(
    [
        dcc.Store(id="store-view", data="conservative"),

        # ── Header ───────────────────────────────────────────────────────────
        html.Header(
            html.Div(
                [
                    html.H1("ScotMove Calculator"),
                    html.P(
                        "Planning a move in Scotland? Calculate your equity, LBTT, legal fees, "
                        "and exactly how much cash you need to save to make your dream home a reality."
                    ),
                ],
                className="header-inner",
            ),
            className="site-header",
        ),

        # ── Ad banner (top) ───────────────────────────────────────────────────
        html.Div(
            html.Div("Advertisement", className="ad-label"),
            className="ad-banner ad-leaderboard",
            id="ad-top",
        ),

        # ── Body ─────────────────────────────────────────────────────────────
        html.Div(
            [
                # ── Sidebar inputs ────────────────────────────────────────────
                html.Aside(
                    [
                        html.Div(
                            [
                                html.H2([html.Span("🏠", className="icon"), " Property Details"]),

                                html.Div(
                                    [
                                        html.P("BUYING", className="section-label"),
                                        html.Label("Target Purchase Price (£)"),
                                        dcc.Input(
                                            id="inp-price",
                                            type="number",
                                            value=300_000,
                                            min=50_000,
                                            step=5_000,
                                            debounce=True,
                                        ),
                                        html.Label("Target Loan-to-Value (LTV)"),
                                        dcc.Dropdown(
                                            id="inp-ltv",
                                            options=[
                                                {"label": f"{v}%", "value": v}
                                                for v in sorted(LTV_SCENARIOS)
                                            ],
                                            value=85,
                                            clearable=False,
                                        ),
                                        html.Div(id="deposit-note", className="deposit-note"),
                                    ],
                                    className="input-section",
                                ),

                                html.Div(
                                    [
                                        html.P("SELLING (CURRENT HOME)", className="section-label"),
                                        html.Label("Outstanding Mortgage (£)"),
                                        dcc.Input(
                                            id="inp-mortgage",
                                            type="number",
                                            value=120_000,
                                            min=0,
                                            step=5_000,
                                            debounce=True,
                                        ),
                                        html.Label("Low Valuation Estimate (£)"),
                                        dcc.Input(
                                            id="inp-val-low",
                                            type="number",
                                            value=200_000,
                                            min=0,
                                            step=5_000,
                                            debounce=True,
                                        ),
                                        html.Label("High Valuation Estimate (£)"),
                                        dcc.Input(
                                            id="inp-val-high",
                                            type="number",
                                            value=220_000,
                                            min=0,
                                            step=5_000,
                                            debounce=True,
                                        ),
                                    ],
                                    className="input-section",
                                ),
                            ],
                            className="card",
                        ),

                        # ── Sidebar ad ────────────────────────────────────────
                        html.Div(
                            html.Div("Advertisement", className="ad-label"),
                            className="ad-banner ad-sidebar",
                            id="ad-sidebar",
                        ),
                    ],
                    className="sidebar",
                ),

                # ── Main output column ────────────────────────────────────────
                html.Main(
                    [
                        # Moving Analysis card
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.H2("Moving Analysis"),
                                        html.Div(
                                            [
                                                html.Button(
                                                    "Conservative",
                                                    id="btn-con",
                                                    n_clicks=0,
                                                    className="toggle-btn active",
                                                ),
                                                html.Button(
                                                    "Optimistic",
                                                    id="btn-opt",
                                                    n_clicks=0,
                                                    className="toggle-btn",
                                                ),
                                            ],
                                            className="toggle-group",
                                        ),
                                    ],
                                    className="card-topbar",
                                ),
                                html.Div(id="kpi-row", className="kpi-row"),
                                dcc.Graph(
                                    id="cashflow-chart", config={"displayModeBar": False}
                                ),
                                html.H3("Cost Breakdown", className="section-title"),
                                html.Div(id="cost-breakdown"),
                            ],
                            className="card",
                        ),

                        # Cash required vs price card
                        html.Div(
                            [
                                html.H2("Cash Required vs Target Price"),
                                html.P(
                                    "How much cash you need to save based on different target purchase prices.",
                                    className="subtitle",
                                ),
                                dcc.Graph(
                                    id="range-chart", config={"displayModeBar": False}
                                ),
                                html.P(
                                    "Positive values (above line) = Cash you need to save.  "
                                    "Negative values (below line) = Surplus cash.",
                                    className="chart-note",
                                ),
                            ],
                            className="card",
                        ),

                        # Monthly payments card
                        html.Div(
                            [
                                html.H2("Estimated Monthly Payments"),
                                html.Div(id="payments-table"),
                                html.P(
                                    "* Rates are indicative market averages. "
                                    "Actual rates depend on credit score and lender.",
                                    className="footnote",
                                ),
                            ],
                            className="card",
                        ),

                        # ── In-content ad ─────────────────────────────────────
                        html.Div(
                            html.Div("Advertisement", className="ad-label"),
                            className="ad-banner ad-leaderboard",
                            id="ad-bottom",
                        ),
                    ],
                    className="output-col",
                ),
            ],
            className="body-layout",
        ),
    ],
    className="app-root",
)

# ── Callbacks ─────────────────────────────────────────────────────────────────


@app.callback(
    Output("store-view", "data"),
    Output("btn-con", "className"),
    Output("btn-opt", "className"),
    Input("btn-con", "n_clicks"),
    Input("btn-opt", "n_clicks"),
)
def toggle_view(n_con, n_opt):
    ctx = dash.callback_context
    view = "conservative"
    if ctx.triggered:
        btn = ctx.triggered[0]["prop_id"].split(".")[0]
        view = "optimistic" if btn == "btn-opt" else "conservative"
    con_cls = "toggle-btn active" if view == "conservative" else "toggle-btn"
    opt_cls = "toggle-btn active" if view == "optimistic" else "toggle-btn"
    return view, con_cls, opt_cls


@app.callback(
    Output("deposit-note", "children"),
    Input("inp-price", "value"),
    Input("inp-ltv", "value"),
)
def deposit_note(price, ltv):
    if not price or not ltv:
        return ""
    dep_pct = 100 - ltv
    return f"You will need a {dep_pct}% deposit for this mortgage"


@app.callback(
    Output("kpi-row", "children"),
    Output("cashflow-chart", "figure"),
    Output("cost-breakdown", "children"),
    Output("range-chart", "figure"),
    Output("payments-table", "children"),
    Input("inp-price", "value"),
    Input("inp-ltv", "value"),
    Input("inp-mortgage", "value"),
    Input("inp-val-low", "value"),
    Input("inp-val-high", "value"),
    Input("store-view", "data"),
)
def update_all(price, ltv, mortgage, val_low, val_high, view):
    price = float(price or 300_000)
    ltv = int(ltv or 85)
    mortgage = float(mortgage or 0)
    val_low = float(val_low or 200_000)
    val_high = float(val_high or val_low)

    sale_price = val_low if view == "conservative" else val_high

    # ── Costs ─────────────────────────────────────────────────────────────
    lbtt = calc_lbtt(price)
    sell_leg = calc_selling_legal(sale_price)
    ea = calc_estate_agent(sale_price)
    total = lbtt + BUYING_LEGAL + sell_leg + ea + HOME_REPORT

    equity = max(0.0, sale_price - mortgage)
    deposit = price * (100 - ltv) / 100
    surplus = equity - deposit - total

    # ── KPI row ───────────────────────────────────────────────────────────
    kpi_row = [
        kpi_card("EQUITY AVAILABLE", equity, "kpi-neutral"),
        kpi_card("TOTAL MOVING COSTS", total, "kpi-red"),
        kpi_card(
            "SURPLUS CASH LEFT",
            surplus,
            "kpi-green" if surplus >= 0 else "kpi-red",
        ),
    ]

    # ── Cash-flow bar chart ───────────────────────────────────────────────
    bar_labels = ["Equity Released", "New Deposit", "Moving Costs", "Surplus Cash"]
    bar_values = [equity, -deposit, -total, surplus]
    bar_colors = [
        "#2ecc71",
        "#e74c3c",
        "#e74c3c",
        "#3498db" if surplus >= 0 else "#e74c3c",
    ]
    cashflow_fig = go.Figure(
        go.Bar(
            x=bar_labels,
            y=bar_values,
            marker_color=bar_colors,
            customdata=[abs(v) for v in bar_values],
            hovertemplate="%{x}<br>£%{customdata:,.0f}<extra></extra>",
        )
    )
    view_label = "Conservative" if view == "conservative" else "Optimistic"
    cashflow_fig.update_layout(
        title=f"Cash Flow Visualization ({view_label})",
        title_font_size=13,
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False,
        margin=dict(l=70, r=20, t=45, b=40),
        yaxis=dict(
            tickprefix="£",
            tickformat=",.0f",
            gridcolor="#f0f0f0",
            zeroline=True,
            zerolinecolor="#ccc",
        ),
        xaxis=dict(showgrid=False),
        height=300,
    )

    # ── Cost breakdown table ──────────────────────────────────────────────
    rows = [
        ("LBTT (Tax)", lbtt, "Estate Agent Fees (Est.)", ea),
        ("Buying Legal Fees", BUYING_LEGAL, "Selling Legal Fees", sell_leg),
        ("Home Report", HOME_REPORT, "Total Fees", total),
    ]
    cost_breakdown = html.Table(
        html.Tbody(
            [
                html.Tr(
                    [
                        html.Td(ll),
                        html.Td(fmt(lv), className="cost-val"),
                        html.Td(rl),
                        html.Td(
                            fmt(rv),
                            className="cost-val total" if rl == "Total Fees" else "cost-val",
                        ),
                    ]
                )
                for ll, lv, rl, rv in rows
            ]
        ),
        className="cost-table",
    )

    # ── Price sensitivity chart ───────────────────────────────────────────
    p_start = max(50_000, round(price - 50_000, -3))
    p_end = round(price + 55_000, -3)
    prices = list(range(int(p_start), int(p_end), 5_000))

    def cash_needed(p: float, val: float) -> float:
        t = (
            calc_lbtt(p)
            + BUYING_LEGAL
            + calc_selling_legal(val)
            + calc_estate_agent(val)
            + HOME_REPORT
        )
        eq = max(0.0, val - mortgage)
        dep = p * (100 - ltv) / 100
        return dep + t - eq  # positive = must save, negative = surplus

    y_con = [cash_needed(p, val_low) for p in prices]
    y_opt = [cash_needed(p, val_high) for p in prices]

    tick_prices = prices[::5]  # label every £25k
    tick_labels = [f"£{p // 1000:.0f}k" for p in tick_prices]

    range_fig = go.Figure()
    range_fig.add_trace(
        go.Scatter(
            x=prices,
            y=y_con,
            name="Conservative Estimate",
            line=dict(color="#e74c3c", width=2),
            mode="lines+markers",
            marker=dict(size=4),
            hovertemplate="Price: £%{x:,.0f}<br>£%{y:,.0f}<extra>Conservative</extra>",
        )
    )
    range_fig.add_trace(
        go.Scatter(
            x=prices,
            y=y_opt,
            name="Optimistic Estimate",
            line=dict(color="#2ecc71", width=2),
            mode="lines+markers",
            marker=dict(size=4),
            hovertemplate="Price: £%{x:,.0f}<br>£%{y:,.0f}<extra>Optimistic</extra>",
        )
    )
    range_fig.add_hline(y=0, line_dash="dash", line_color="#aaa", line_width=1)
    range_fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=70, r=20, t=20, b=60),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.3,
            xanchor="center",
            x=0.5,
        ),
        yaxis=dict(
            tickprefix="£",
            tickformat=",.0f",
            gridcolor="#f0f0f0",
            zeroline=True,
            zerolinecolor="#ccc",
        ),
        xaxis=dict(
            tickvals=tick_prices,
            ticktext=tick_labels,
            showgrid=False,
        ),
        height=320,
    )

    # ── Monthly payments table ────────────────────────────────────────────
    header = html.Tr(
        [
            html.Th("LTV"),
            html.Th("DEPOSIT"),
            html.Th("EST. RATE"),
            html.Th("MONTHLY (25Y)"),
            html.Th("MONTHLY (30Y)"),
        ]
    )
    body_rows = []
    for v, rate in LTV_SCENARIOS.items():
        dep = price * (100 - v) / 100
        principal = price - dep
        m25 = monthly_repayment(principal, rate, 25)
        m30 = monthly_repayment(principal, rate, 30)
        selected = v == ltv
        body_rows.append(
            html.Tr(
                [
                    html.Td(f"{v}% LTV"),
                    html.Td(fmt(dep)),
                    html.Td(f"{rate}%"),
                    html.Td(fmt(m25), className="bold" + (" highlight" if selected else "")),
                    html.Td(fmt(m30)),
                ],
                className="selected-row" if selected else "",
            )
        )

    payments_table = html.Table(
        [html.Thead(header), html.Tbody(body_rows)],
        className="payments-tbl",
    )

    return kpi_row, cashflow_fig, cost_breakdown, range_fig, payments_table


if __name__ == "__main__":
    app.run(debug=True)
