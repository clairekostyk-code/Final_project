# Microsoft.app.py
# Microsoft (MSFT) dashboard panel – Dash + Plotly + yfinance

# -------- IMPORTS --------
import dash
from dash import dcc, html
from dash.dependencies import Input, Output

import yfinance as yf
import pandas as pd
import plotly.graph_objects as go


# -------- DATA LOADING FUNCTION --------
def load_stock_data(ticker: str = "MSFT", period: str = "5y") -> pd.DataFrame:
    """
    Download price data for a given ticker and period.
    Adds daily returns, cumulative returns and moving averages.
    Handles both 'Adj Close' and 'Close' from yfinance.
    """
    df = yf.download(ticker, period=period, auto_adjust=False)

    # Turning index into a normal column
    df = df.reset_index()
    df.rename(columns={df.columns[0]: "Date"}, inplace=True)

    # Deciding which column to treat as the main price column
    if "Adj Close" in df.columns:
        price_col = "Adj Close"
    else:
        price_col = "Close"

    # Using a unified name so the rest of the code is simple
    df["Price"] = df[price_col]

    # Extra columns
    df["Return"] = df["Price"].pct_change()
    df["CumReturn"] = (1 + df["Return"]).cumprod() - 1
    df["SMA_50"] = df["Price"].rolling(50).mean()
    df["SMA_200"] = df["Price"].rolling(200).mean()

    return df


# -------- DASH APP --------
app = dash.Dash(__name__)
app.title = "Microsoft Dashboard"

app.layout = html.Div(
    style={"padding": "20px", "fontFamily": "Times New Roman"},
    children=[
        html.H2("Microsoft (MSFT) – Price & Moving Averages"),

        html.Label("Select time period:"),
        dcc.Dropdown(
            id="msft-period",
            options=[
                {"label": "1 year", "value": "1y"},
                {"label": "3 years", "value": "3y"},
                {"label": "5 years", "value": "5y"},
                {"label": "10 years", "value": "10y"},
                {"label": "50 years", "value": "50y"},
                {"label": "100 years", "value": "100y"},
                {"label": "All available", "value": "all"},
            ],
            value="5y",
            clearable=False,
            style={"width": "220px", "marginBottom": "20px"},
        ),

        dcc.Graph(id="msft-price-chart"),

        html.Div(
            id="msft-metrics",
            style={
                "marginTop": "20px", 
                "fontSize": "16px",
                "fontFamily": "Times New Roman"
            },
        ),

        html.H4("Explanation: Golden Cross & Death Cross"),
        html.P(
            "The 50-day Simple Moving Average (SMA 50) represents the short-term trend, "
            "while the 200-day Simple Moving Average (SMA 200) represents the long-term trend."
        ),
        html.Ul(
            children=[
                html.Li(
                    "Golden Cross: SMA 50 crosses above SMA 200. "
                    "Often interpreted as a bullish (positive) signal."
                ),
                html.Li(
                    "Death Cross: SMA 50 crosses below SMA 200. "
                    "Often interpreted as a bearish (negative) signal."
                ),
            ]
        ),
        html.P(
            "In the chart, Golden Crosses are marked with golden upward triangles, "
            "and Death Crosses with black downward triangles."
        ),
    ],
)


# -------- CALLBACK --------
@app.callback(
    Output("msft-price-chart", "figure"),
    Output("msft-metrics", "children"),
    Input("msft-period", "value"),
)
def update_msft_panel(period: str):
    """
    Update the Microsoft panel when the user changes the time period.
    Adds markers for Golden Cross (SMA 50 crosses above SMA 200)
    and Death Cross (SMA 50 crosses below SMA 200).
    """
    ticker = "MSFT"
    df = load_stock_data(ticker=ticker, period=period)

    # --- Build base figure (Price + SMAs) ---
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["Price"],
            mode="lines",
            name="Price",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["SMA_50"],
            mode="lines",
            name="SMA 50",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["SMA_200"],
            mode="lines",
            name="SMA 200",
        )
    )

    # --- Find Golden Cross & Death Cross points ---
    # Condition: is SMA_50 above SMA_200?
    cond = df["SMA_50"] > df["SMA_200"]

    # Golden Cross: condition goes from False -> True
    golden_cross = cond & (~cond.shift(1).fillna(False))

    # Death Cross: condition goes from True -> False
    death_cross = (~cond) & (cond.shift(1).fillna(False))

    golden_df = df[golden_cross]
    death_df = df[death_cross]

    # Add markers for Golden Cross
    if not golden_df.empty:
        fig.add_trace(
            go.Scatter(
                x=golden_df["Date"],
                y=golden_df["Price"],
                mode="markers",
                name="Golden Cross",
                marker=dict(
                color="gold",
                size=12,
                symbol="triangle-up",
                ),
            )
        )

    # Add markers for Death Cross
    if not death_df.empty:
        fig.add_trace(
            go.Scatter(
                x=death_df["Date"],
                y=death_df["Price"],
                mode="markers",
                name="Death Cross",
                marker=dict(
                    color="black",
                    size=12,
                    symbol="triangle-down",
                ),
            )
        )

    fig.update_layout(
        title=f"MSFT price development ({period})",
        xaxis_title="Date",
        yaxis_title="Price (USD)",
        legend_title="Series",
        hovermode="x unified",
        height=600,
        font=dict(
            family="Times New Roman",
            size=14,
        )
    )

    # --- Metrics ---
    last_row = df.iloc[-1]
    last_price = float(last_row["Price"])
    cum_return = float(last_row["CumReturn"])

    metrics = [
        html.P(f"Latest closing price: {last_price:.2f} USD"),
        html.P(f"Cumulative return over period: {cum_return:.2%}"),
    ]

    return fig, metrics


# -------- RUN APP --------
if __name__ == "__main__":
    app.run(debug=True)