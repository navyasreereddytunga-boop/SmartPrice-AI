"""
charts.py — Plotly chart builders for SmartPrice AI.
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd


ORANGE = "#FF6B35"
DARK   = "#1E1E2E"
GREEN  = "#38A169"
RED    = "#E53E3E"
BLUE   = "#4299E1"
GRAY   = "#718096"


def _base_layout(title: str = "", dark_mode: bool = False) -> dict:
    bg = "#1E1E2E" if dark_mode else "#FFFFFF"
    paper = "#16213E" if dark_mode else "#F7F7F7"
    font_color = "#EAEAEA" if dark_mode else "#2D3748"
    grid_color = "#2D3748" if dark_mode else "#E2E8F0"

    return dict(
        title=dict(text=title, font=dict(size=16, color=font_color)),
        paper_bgcolor=paper,
        plot_bgcolor=bg,
        font=dict(family="Inter, sans-serif", color=font_color, size=12),
        xaxis=dict(gridcolor=grid_color, showgrid=True, zeroline=False),
        yaxis=dict(gridcolor=grid_color, showgrid=True, zeroline=False),
        margin=dict(l=40, r=20, t=50, b=40),
        hovermode="x unified",
    )


def price_history_chart(history: list[dict], product: dict,
                         prediction: dict = None, dark_mode: bool = False):
    """Line chart with actual prices + predicted line + target band."""
    if not history:
        return go.Figure()

    df = pd.DataFrame(history)
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])

    target = product.get("target_price", 0)

    fig = go.Figure()

    # Target band
    fig.add_hrect(
        y0=0, y1=target,
        fillcolor="rgba(56, 161, 105, 0.08)",
        layer="below", line_width=0,
        annotation_text="Target zone", annotation_position="top left",
        annotation_font=dict(size=10, color=GREEN)
    )

    # Target price line
    fig.add_hline(
        y=target, line_dash="dash", line_color=GREEN, line_width=1.5,
        annotation_text=f"Target ₹{target:,.0f}",
        annotation_position="bottom right",
        annotation_font=dict(color=GREEN, size=11)
    )

    # Actual price line
    fig.add_trace(go.Scatter(
        x=df["scraped_at"], y=df["price"],
        mode="lines+markers",
        name="Actual Price",
        line=dict(color=ORANGE, width=2.5),
        marker=dict(size=6, color=ORANGE),
        hovertemplate="<b>₹%{y:,.0f}</b><br>%{x|%d %b %Y %H:%M}<extra></extra>",
    ))

    # Prediction line
    if prediction and prediction.get("success"):
        pred_dates = pd.to_datetime(prediction["predicted_dates"])
        pred_prices = prediction["predicted_prices"]
        fig.add_trace(go.Scatter(
            x=pred_dates, y=pred_prices,
            mode="lines+markers",
            name="AI Prediction",
            line=dict(color=BLUE, width=2, dash="dot"),
            marker=dict(size=5, color=BLUE, symbol="diamond"),
            hovertemplate="<b>Predicted: ₹%{y:,.0f}</b><br>%{x|%d %b}<extra></extra>",
        ))

    layout = _base_layout(f"Price History — {product.get('nickname', '')}", dark_mode)
    layout["yaxis"]["tickprefix"] = "₹"
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    fig.update_layout(**layout)
    return fig


def price_comparison_chart(products: list[dict], dark_mode: bool = False):
    """Bar chart comparing current vs target prices for all products."""
    if not products:
        return go.Figure()

    names   = [p["nickname"][:20] for p in products]
    current = [p.get("current_price") or 0 for p in products]
    target  = [p.get("target_price") or 0 for p in products]

    fig = go.Figure(data=[
        go.Bar(name="Current Price", x=names, y=current,
               marker_color=ORANGE, text=[f"₹{v:,.0f}" for v in current],
               textposition="outside"),
        go.Bar(name="Target Price", x=names, y=target,
               marker_color=GREEN, text=[f"₹{v:,.0f}" for v in target],
               textposition="outside"),
    ])

    layout = _base_layout("Current vs Target Price Comparison", dark_mode)
    layout["barmode"] = "group"
    layout["yaxis"]["tickprefix"] = "₹"
    fig.update_layout(**layout)
    return fig


def price_drop_gauge(current: float, target: float, original: float,
                     dark_mode: bool = False):
    """Gauge chart showing how close price is to target."""
    if not original or original == 0:
        original = current

    pct = max(0, min(100, (original - current) / original * 100))

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=current,
        delta={"reference": target, "valueformat": ",.0f", "prefix": "₹"},
        number={"prefix": "₹", "valueformat": ",.0f"},
        title={"text": "Current Price", "font": {"size": 14}},
        gauge={
            "axis": {"range": [0, original], "tickprefix": "₹"},
            "bar": {"color": ORANGE},
            "steps": [
                {"range": [0, target], "color": "rgba(56, 161, 105, 0.2)"},
                {"range": [target, original], "color": "rgba(229, 62, 62, 0.1)"},
            ],
            "threshold": {
                "line": {"color": GREEN, "width": 3},
                "thickness": 0.75, "value": target
            },
        }
    ))

    bg = "#16213E" if dark_mode else "#F7F7F7"
    fig.update_layout(
        paper_bgcolor=bg,
        font=dict(family="Inter, sans-serif",
                  color="#EAEAEA" if dark_mode else "#2D3748"),
        height=240, margin=dict(l=20, r=20, t=40, b=10)
    )
    return fig


def price_distribution_histogram(history: list[dict], target: float,
                                  dark_mode: bool = False):
    """Histogram of price distribution with target marker."""
    if not history:
        return go.Figure()

    prices = [h["price"] for h in history]
    fig = go.Figure()

    fig.add_trace(go.Histogram(
        x=prices, nbinsx=20,
        name="Price distribution",
        marker_color=ORANGE, opacity=0.7,
        hovertemplate="Price range: ₹%{x}<br>Frequency: %{y}<extra></extra>",
    ))

    fig.add_vline(x=target, line_dash="dash", line_color=GREEN, line_width=2,
                  annotation_text=f"Target ₹{target:,.0f}", annotation_position="top right")

    layout = _base_layout("Price Distribution", dark_mode)
    layout["xaxis"]["tickprefix"] = "₹"
    fig.update_layout(**layout)
    return fig


def admin_alerts_chart(alerts_data: list[dict], dark_mode: bool = False):
    """Pie chart of alert channels."""
    if not alerts_data:
        return go.Figure()

    channels = {}
    for a in alerts_data:
        channels[a.get("channel", "unknown")] = channels.get(a.get("channel"), 0) + 1

    fig = go.Figure(go.Pie(
        labels=list(channels.keys()),
        values=list(channels.values()),
        hole=0.5,
        marker=dict(colors=[ORANGE, BLUE, GREEN, GRAY]),
    ))

    layout = _base_layout("Alerts by Channel", dark_mode)
    fig.update_layout(**layout)
    return fig
