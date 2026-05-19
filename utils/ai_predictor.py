"""
ai_predictor.py — ML-based price prediction and drop probability.
Uses Linear Regression on historical price data.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


def _prepare_data(history: list[dict]):
    """Convert price history to numpy arrays."""
    if len(history) < 2:
        return None, None

    df = pd.DataFrame(history)
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])
    df = df.sort_values("scraped_at")

    # X = hours since first record
    t0 = df["scraped_at"].iloc[0]
    df["hours"] = (df["scraped_at"] - t0).dt.total_seconds() / 3600

    X = df["hours"].values.reshape(-1, 1)
    y = df["price"].values
    return X, y, df


def predict_future_prices(history: list[dict], days_ahead: int = 7) -> dict:
    """
    Predict price for next N days using Linear Regression.
    Returns dict with predictions, trend, and confidence.
    """
    result = {
        "success": False,
        "trend": "unknown",
        "slope": 0,
        "predicted_prices": [],
        "predicted_dates": [],
        "confidence": 0,
        "message": "Not enough data",
    }

    if len(history) < 3:
        result["message"] = "Need at least 3 data points for prediction"
        return result

    try:
        from sklearn.linear_model import LinearRegression
        from sklearn.preprocessing import StandardScaler
        from sklearn.metrics import r2_score

        data = _prepare_data(history)
        if data[0] is None:
            return result
        X, y, df = data

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        model = LinearRegression()
        model.fit(X_scaled, y)

        # R² score as confidence proxy
        y_pred = model.predict(X_scaled)
        r2 = max(0, r2_score(y, y_pred))
        confidence = round(r2 * 100, 1)

        # Predict future
        last_hours = X[-1][0]
        future_hours = [last_hours + 24 * i for i in range(1, days_ahead + 1)]
        future_X_scaled = scaler.transform(np.array(future_hours).reshape(-1, 1))
        future_prices = model.predict(future_X_scaled)
        future_prices = np.maximum(future_prices, 0)  # prices can't be negative

        # Dates for future points
        last_date = df["scraped_at"].iloc[-1]
        future_dates = [(last_date + timedelta(days=i)).strftime("%Y-%m-%d")
                        for i in range(1, days_ahead + 1)]

        # Slope interpretation
        slope = model.coef_[0]
        if abs(slope) < 0.5:
            trend = "stable"
        elif slope < 0:
            trend = "decreasing"
        else:
            trend = "increasing"

        result.update({
            "success": True,
            "trend": trend,
            "slope": round(float(slope), 4),
            "predicted_prices": [round(float(p), 2) for p in future_prices],
            "predicted_dates": future_dates,
            "confidence": confidence,
            "message": f"Prediction based on {len(history)} data points",
        })

    except Exception as e:
        result["message"] = f"Prediction error: {e}"

    return result


def calculate_drop_probability(history: list[dict], target_price: float) -> dict:
    """
    Estimate probability that price will drop to target within 7 days.
    Returns: probability category + percentage.
    """
    result = {
        "probability": 0,
        "category": "Unknown",
        "color": "gray",
        "emoji": "❓",
    }

    if len(history) < 2:
        return result

    prices = [h["price"] for h in history]
    current = prices[-1]

    if current <= target_price:
        return {
            "probability": 100,
            "category": "Already at target!",
            "color": "green",
            "emoji": "✅",
        }

    prediction = predict_future_prices(history, days_ahead=7)

    if not prediction["success"]:
        # Fallback: use price volatility
        std = np.std(prices)
        gap = current - target_price
        prob = max(0, min(100, (std / gap) * 50)) if gap > 0 else 100
    else:
        predicted = prediction["predicted_prices"]
        # Check if any predicted price hits target
        hits = sum(1 for p in predicted if p <= target_price)
        base_prob = (hits / len(predicted)) * 70

        # Adjust for trend
        if prediction["trend"] == "decreasing":
            base_prob += 20
        elif prediction["trend"] == "increasing":
            base_prob -= 15

        prob = max(0, min(95, base_prob))

    prob = round(prob)

    if prob >= 60:
        category, color, emoji = "High chance of drop", "green", "🟢"
    elif prob >= 30:
        category, color, emoji = "Medium chance", "orange", "🟡"
    else:
        category, color, emoji = "Low chance", "red", "🔴"

    result.update({
        "probability": prob,
        "category": category,
        "color": color,
        "emoji": emoji,
    })
    return result


def get_price_statistics(history: list[dict]) -> dict:
    """Compute descriptive stats for a product's price history."""
    if not history:
        return {}

    prices = [h["price"] for h in history]
    return {
        "current": prices[-1],
        "lowest": min(prices),
        "highest": max(prices),
        "average": round(np.mean(prices), 2),
        "std_dev": round(np.std(prices), 2),
        "volatility": "High" if np.std(prices) > np.mean(prices) * 0.05 else "Low",
        "data_points": len(prices),
    }
