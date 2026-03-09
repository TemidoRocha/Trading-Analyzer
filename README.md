# Trading Analyzer 📈

Professional stock technical analysis tool with advanced indicators and intelligent confidence scoring.

## Features

✨ **5 Powerful Technical Indicators:**

1. **MA50/MA200 Golden Cross Detection** - Identifies major trend changes
2. **RSI (Relative Strength Index)** - Measures momentum and overbought/oversold conditions
3. **MACD (Moving Average Convergence Divergence)** - Detects trend direction and momentum
4. **Bollinger Bands** - Analyzes volatility and price extremes
5. **Volume Trend Analysis** - Confirms price movements with volume data

🎯 **Intelligent Confidence Scoring (0-100)** - Weighted analysis of all indicators

📊 **Professional Analysis Reports** - Clear, detailed technical analysis reports

💹 **Interactive Ticker Selection** - Easily change and analyze different stocks

## Installation

1. **Clone or download this repository**

2. **Install required packages:**
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Run the analyzer:
```bash
python trading_analyzer.py
```

Then enter any stock ticker symbol when prompted:
```
Enter stock ticker (e.g., AAPL, MSFT, TSLA): AAPL
```

### Advanced Usage

You can also use the analyzer as a module in your own scripts:

```python
from trading_analyzer import TradingAnalyzer

# Create analyzer instance
analyzer = TradingAnalyzer(ticker="AAPL", period="6mo")

# Run analysis
if analyzer.run_analysis():
    # Generate report
    analyzer.generate_report()
    
    # Access individual indicators
    print(f"Confidence Score: {analyzer.analysis['confidence']['score']}")
    print(f"RSI Value: {analyzer.analysis['rsi']['value']}")
```

## Indicator Details

### 1. Golden Cross (MA50/MA200)
- **Score: 95** - Golden Cross detected (MA50 crosses above MA200)
- **Score: 70** - Bullish (MA50 > MA200)
- **Score: 30** - Bearish (MA50 < MA200)
- **Score: 5** - Death Cross detected (MA50 crosses below MA200)

### 2. RSI (14-period)
- **≥70** - Overbought (potential reversal)
- **≤30** - Oversold (potential bounce)
- **50-70** - Bullish momentum
- **30-50** - Bearish momentum

### 3. MACD
- **Bullish Crossover** - MACD crosses above signal line
- **Bearish Crossover** - MACD crosses below signal line
- **Above Signal** - Bullish trend continuation
- **Below Signal** - Bearish trend continuation

### 4. Bollinger Bands
- **At Upper Band** - Overbought conditions
- **At Lower Band** - Oversold conditions
- **Within Bands** - Normal price action

### 5. Volume Analysis
- **High Volume Rally** - Strong buying pressure (2x+ average volume)
- **High Volume Selloff** - Strong selling pressure
- **Above Average** - Increased market interest
- **Below Average** - Weak conviction

## Example Output

```
============================================================
   PROFESSIONAL TECHNICAL ANALYSIS REPORT
============================================================

Ticker: AAPL
Date: 2026-03-06 10:30:00
Period: 6mo
Current Price: $175.43

============================================================
   OVERALL CONFIDENCE SCORE
============================================================

Confidence Score: 72.5/100
Signal: STRONG_BUY
🟢 STRONG BUY - Multiple bullish indicators aligned

Individual Indicator Scores:
  • Golden Cross: 70
  • RSI: 65.5
  • MACD: 85
  • Bollinger Bands: 50.0
  • Volume: 75.0

...
```

## Confidence Score Interpretation

- **75-100** 🟢 **STRONG BUY** - Multiple bullish indicators aligned
- **60-74** 🟢 **BUY** - Bullish trend with good momentum
- **45-59** 🟡 **NEUTRAL** - Mixed signals, wait for clearer trend
- **30-44** 🔴 **SELL** - Bearish trend developing
- **0-29** 🔴 **STRONG SELL** - Multiple bearish indicators aligned

## Requirements

- Python 3.7+
- yfinance (for real-time stock data)
- pandas (for data analysis)
- numpy (for calculations)

## Customization

You can customize the analysis parameters:

```python
# Change data period
analyzer = TradingAnalyzer(ticker="AAPL", period="1y")  # 1 year of data

# The following parameters are customizable in the code:
# - RSI period (default: 14)
# - MACD periods (default: 12, 26, 9)
# - Bollinger Bands period and std dev (default: 20, 2)
# - Volume comparison periods (default: 20, 50)
```

## Limitations & Disclaimer

⚠️ **IMPORTANT**: This tool is for **educational purposes only** and should **NOT** be considered financial advice.

- Past performance does not guarantee future results
- Technical analysis is just one aspect of stock evaluation
- Always do your own research (DYOR)
- Consult with a qualified financial advisor before making investment decisions
- The creators are not responsible for any trading losses

## Supported Tickers

Any ticker available on Yahoo Finance:
- US Stocks: AAPL, MSFT, GOOGL, TSLA, AMZN, etc.
- International Stocks: Check Yahoo Finance for ticker format
- ETFs: SPY, QQQ, VOO, etc.
- Crypto: BTC-USD, ETH-USD, etc.

## License

This project is open source and available for educational use.

## Contributing

Contributions are welcome! Feel free to submit issues or pull requests.

---

**Happy Trading! 📊💰**

*Remember: Trade responsibly and never invest more than you can afford to lose.*
