# Uptrend Analyzer Report

**Generated:** 2026-12-14 22:28:44
**Data Source:** Monty's Uptrend Ratio Dashboard (GitHub CSV)
**API Key Required:** No

---

## Overall Assessment

| Metric | Value |
|--------|-------|
| **Composite Score** | **30.8/100** |
| **Zone** | 🟠 Cautious |
| **Zone Detail** | Cautious-Upper |
| **Zone Proximity** | **Near boundary: -9.2 points from 40 (below)** |
| **Exposure Guidance** | Defensive (30-60%) |
| **Warning Penalty** | -3 (raw: 33.8/100) |
| **Active Warnings** | 1: SECTOR DIVERGENCE WARNING |
| **Strongest Component** | Sector Rotation (58/100) |
| **Weakest Component** | Market Breadth (Overall) (6/100) |
| **Data Quality** | Complete (5/5 components) |
| **Evaluation Coverage** | 12/12 worksheets (complete) |
| **Confidence** | High (moderate, Both regime coverage) |

> **Guidance:** Weak breadth environment. Prioritize capital preservation over gains.

---

## Active Warnings

### SECTOR DIVERGENCE WARNING
> Significant divergence detected within sector groups. Some sectors within the same group are moving in opposite directions, suggesting hidden risk beneath the averages.

- Verify individual sector trends before entering positions
- Avoid sectors diverging from their group majority
- Monitor for group convergence or further deterioration

---

## Current Market Snapshot

| Metric | Value |
|--------|-------|
| Uptrend Ratio | 10.3% |
| 10-Day MA | 15.9% |
| Trend | down |
| Slope | -0.0063 |
| Distance from 37% (Overbought) | -26.7pp |
| Distance from 9.7% (Oversold) | +0.6pp |
| Date | 2026-12-11 |

---

## Component Scores

| # | Component | Weight | Score | Contribution | Signal |
|---|-----------|--------|-------|--------------|--------|
| 1 | **Market Breadth (Overall)** | 30% | ░░░░ 6 | 1.8 | CRISIS: 10.3% uptrend ratio, trend down |
| 2 | **Sector Participation** | 25% | ██░░ 44 | 11.0 | MODERATE: 3/11 sectors uptrending, spread 25.3% |
| 3 | **Sector Rotation** | 15% | ██░░ 58 | 8.7 | BALANCED: Cyclical-Defensive gap 2.7pp |
| 4 | **Momentum** | 20% | ██░░ 57 | 11.4 | NEUTRAL MOMENTUM: slope=-0.0025, strong accelerating |
| 5 | **Historical Context** | 10% | ░░░░ 9 | 0.9 | HISTORICALLY LOW: 10.3% at 9.4th percentile historically |

---

## Component Details

### 1. Market Breadth (Overall)

- **Uptrend Ratio:** 10.3%
- **10-Day MA:** 15.9%
- **Trend:** down
- **Slope:** -0.0063
- **Trend Adjustment:** -5

### 2. Sector Participation

- **Uptrending Sectors:** 3/11
- **Count Score:** 20/100
- **Spread:** 25.3% (score: 79/100)
- **Overbought (>37%):** 0 sectors ()
- **Oversold (<9.7%):** 6 sectors (Consumer Cyclical, Industrials, Utilities, Energy, Financial, Basic Materials)

### 3. Sector Rotation

- **Cyclical Avg:** 13.4%
- **Defensive Avg:** 10.7%
- **Commodity Avg:** 2.8%
- **Cyclical-Defensive Gap:** 2.7pp
- **Divergence Warning:** YES (penalty: -5)
  - **Cyclical Divergence:** std=0.0854, spread=0.2472
    - Outlier: Communication Services (deviation: +0.1421)
    - Trend dissenter: Communication Services (up vs majority down)
  - **Defensive Divergence:** std=0.0486, spread=0.1367
    - Trend dissenter: Utilities (up vs majority down)

**Cyclical Sectors:**

| Sector | Ratio | Trend | Slope |
|--------|-------|-------|-------|
| Technology | 17.8% | Down | -0.0030 |
| Consumer Cyclical | 9.5% | Down | -0.0085 |
| Communication Services | 27.6% | Up | +0.0036 |
| Financial | 2.9% | Down | -0.0074 |
| Industrials | 9.2% | Down | -0.0046 |


**Defensive Sectors:**

| Sector | Ratio | Trend | Slope |
|--------|-------|-------|-------|
| Utilities | 4.1% | Up | +0.0014 |
| Consumer Defensive | 11.2% | Down | -0.0130 |
| Healthcare | 17.7% | Down | -0.0125 |
| Real Estate | 9.9% | Down | -0.0087 |


**Commodity Sectors:**

| Sector | Ratio | Trend | Slope |
|--------|-------|-------|-------|
| Energy | 3.4% | Up | +0.0020 |
| Basic Materials | 2.3% | Down | -0.0058 |


### 4. Momentum

- **Raw Slope:** -0.0063 
- **Smoothed Slope (EMA(3)):** -0.0025 (score: 49/100)
- **Acceleration (10v10):** 0.009606 (strong_accelerating, score: 90/100)
- **Sector Slope Breadth:** 3/11 positive (score: 27/100)

### 5. Historical Context

- **Current Ratio:** 10.3%
- **Percentile Rank:** 9.4th
- **Historical Range:** 1.1% - 44.3%
- **Historical Median:** 23.1%
- **30-Day Avg:** 17.7%
- **90-Day Avg:** 19.5%
- **Data Points:** 859 (2023-08-11 to 2026-12-11)
- **Confidence:** High (sample: moderate, regime: Both, recency: balanced)

---

## Sector Heatmap

| Rank | Sector | Ratio | Count/Total | 10MA | Trend | Slope | Status |
|------|--------|-------|-------------|------|-------|-------|--------|
| 1 | Communication Services | 27.6% | 29/105 | 27.4% | Up | +0.0036 | Normal |
| 2 | Technology | 17.8% | 67/376 | 25.3% | Down | -0.0030 | Normal |
| 3 | Healthcare | 17.7% | 70/395 | 26.3% | Down | -0.0125 | Normal |
| 4 | Consumer Defensive | 11.2% | 13/116 | 17.8% | Down | -0.0130 | Normal |
| 5 | Real Estate | 9.9% | 13/131 | 13.4% | Down | -0.0087 | Normal |
| 6 | Consumer Cyclical | 9.5% | 26/273 | 14.3% | Down | -0.0085 | Oversold |
| 7 | Industrials | 9.2% | 34/370 | 15.9% | Down | -0.0046 | Oversold |
| 8 | Utilities | 4.1% | 3/74 | 2.5% | Up | +0.0014 | Oversold |
| 9 | Energy | 3.4% | 5/149 | 10.9% | Up | +0.0020 | Oversold |
| 10 | Financial | 2.9% | 17/586 | 6.9% | Down | -0.0074 | Oversold |
| 11 | Basic Materials | 2.3% | 3/132 | 6.8% | Down | -0.0058 | Oversold |

> **Note on Status vs Trend:**
> Status (Overbought/Normal/Oversold) reflects the ratio *level* relative to thresholds.
> Trend (Up/Down) reflects the *direction* of the 10-day MA slope.
> These can diverge:
> - **Overbought + Down** = high level but momentum rolling over (warning)
> - **Oversold + Up** = low level but momentum improving (potential recovery)
> - **Utilities**: Oversold (4.1%) / Trend Up
> - **Energy**: Oversold (3.4%) / Trend Up

---

## Recommended Actions

**Zone:** Cautious (Cautious-Upper)
**Exposure Guidance:** Defensive (30-60%)

- Significant cash allocation (40-70%)
- Only hold strongest leaders in uptrending sectors
- Tight stops on all positions
- Consider defensive sector allocation
- No new aggressive entries

---

## Methodology

This analysis uses Monty's Uptrend Ratio Dashboard data to assess market breadth health.
The dashboard tracks ~2,800 US stocks across 11 sectors, measuring the percentage in uptrends.

**5-Component Scoring System (0-100, higher = healthier):**

1. **Market Breadth (30%):** Overall uptrend ratio level and trend direction
2. **Sector Participation (25%):** Number of uptrending sectors and spread uniformity
3. **Sector Rotation (15%):** Cyclical vs Defensive vs Commodity balance
4. **Momentum (20%):** Slope direction, acceleration, and sector slope breadth
5. **Historical Context (10%):** Percentile rank in historical distribution

**Key Thresholds (Monty's Dashboard):** Overbought = 37%, Oversold = 9.7%

For detailed methodology, see `references/uptrend_methodology.md`.

---

**Disclaimer:** This analysis is for educational and informational purposes only. Not investment advice. Past patterns may not predict future outcomes. Conduct your own research and consult a financial advisor before making investment decisions.
