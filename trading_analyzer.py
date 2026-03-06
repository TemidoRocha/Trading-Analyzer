"""
Trading Analyzer - Professional Stock Analysis Tool
Features: MA Golden Cross, RSI, MACD, Bollinger Bands, Volume Analysis, Confidence Scoring
"""

import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta


class TradingAnalyzer:
    def __init__(self, ticker: str, period: str = "6mo", data_file: str = None):
        """
        Initialize the Trading Analyzer
        
        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
            period: Historical data period (default: 6mo)
            data_file: Optional path to JSON file with stock data
        """
        self.ticker = ticker.upper()
        self.period = period
        self.data_file = data_file
        self.data = None
        self.analysis = {}
        
    def fetch_data(self):
        """Fetch or load historical stock data"""
        # Try loading from JSON if file is provided
        if self.data_file:
            return self.load_from_json()
        
        # Otherwise fetch from yfinance
        try:
            stock = yf.Ticker(self.ticker)
            self.data = stock.history(period=self.period)
            
            if self.data.empty:
                raise ValueError(f"No data found for ticker: {self.ticker}")
                
            print(f"✓ Successfully fetched {len(self.data)} days of data for {self.ticker}")
            return True
        except Exception as e:
            print(f"✗ Error fetching data: {e}")
            return False
    
    def load_from_json(self):
        """Load historical stock data from JSON file"""
        try:
            if not os.path.exists(self.data_file):
                print(f"✗ File not found: {self.data_file}")
                return False
            
            with open(self.data_file, 'r') as f:
                json_data = json.load(f)
            
            # Handle Yahoo Finance JSON format
            if 'chart' in json_data and 'result' in json_data['chart']:
                result = json_data['chart']['result'][0]
                meta = result.get('meta', {})
                timestamps = result.get('timestamp', [])
                quotes = result.get('indicators', {}).get('quote', [{}])[0]
                
                self.ticker = meta.get('symbol', self.ticker)
                
                # Create DataFrame from the data
                df_data = {
                    'Date': pd.to_datetime(timestamps, unit='s'),
                    'Open': quotes.get('open', []),
                    'High': quotes.get('high', []),
                    'Low': quotes.get('low', []),
                    'Close': quotes.get('close', []),
                    'Volume': quotes.get('volume', [])
                }
                
                self.data = pd.DataFrame(df_data)
                self.data.set_index('Date', inplace=True)
                self.data = self.data.dropna()
                
                print(f"✓ Successfully loaded {len(self.data)} days of data from {self.data_file}")
                print(f"  Ticker: {self.ticker}")
                return True
            
            # Handle simple CSV-like JSON format
            elif isinstance(json_data, list):
                self.data = pd.DataFrame(json_data)
                if 'Date' in self.data.columns:
                    self.data['Date'] = pd.to_datetime(self.data['Date'])
                    self.data.set_index('Date', inplace=True)
                print(f"✓ Successfully loaded {len(self.data)} days of data from {self.data_file}")
                return True
            
            # Handle dict with data arrays
            elif isinstance(json_data, dict) and 'dates' in json_data:
                self.data = pd.DataFrame(json_data)
                self.data['dates'] = pd.to_datetime(self.data['dates'])
                self.data.set_index('dates', inplace=True)
                print(f"✓ Successfully loaded {len(self.data)} days of data from {self.data_file}")
                return True
            
            else:
                print(f"✗ Unknown JSON format in {self.data_file}")
                return False
                
        except Exception as e:
            print(f"✗ Error loading JSON file: {e}")
            return False
    
    def calculate_moving_averages(self):
        """Calculate MA50 and MA200"""
        self.data['MA50'] = self.data['Close'].rolling(window=50).mean()
        self.data['MA200'] = self.data['Close'].rolling(window=200).mean()
    
    def detect_golden_cross(self):
        """Detect MA50/MA200 Golden Cross or Death Cross"""
        current_price = self.data['Close'].iloc[-1]
        
        if len(self.data) < 200:
            current_ma50 = self.data['MA50'].iloc[-1] if len(self.data) >= 50 else current_price
            self.analysis['golden_cross'] = {
                'status': 'INSUFFICIENT_DATA',
                'signal': 'NEUTRAL',
                'score': 50,
                'message': 'Not enough data for 200-day MA',
                'ma50': round(current_ma50, 2) if len(self.data) >= 50 else 'N/A',
                'ma200': 'N/A',
                'current_price': round(current_price, 2)
            }
            return
        
        current_ma50 = self.data['MA50'].iloc[-1]
        current_ma200 = self.data['MA200'].iloc[-1]
        prev_ma50 = self.data['MA50'].iloc[-2]
        prev_ma200 = self.data['MA200'].iloc[-2]
        
        # Golden Cross: MA50 crosses above MA200
        if prev_ma50 <= prev_ma200 and current_ma50 > current_ma200:
            signal = 'GOLDEN_CROSS'
            score = 95
            message = '🌟 GOLDEN CROSS DETECTED! Strong bullish signal'
        # Death Cross: MA50 crosses below MA200
        elif prev_ma50 >= prev_ma200 and current_ma50 < current_ma200:
            signal = 'DEATH_CROSS'
            score = 5
            message = '⚠️ DEATH CROSS DETECTED! Strong bearish signal'
        # Bullish position (MA50 > MA200)
        elif current_ma50 > current_ma200:
            signal = 'BULLISH'
            score = 70
            message = 'MA50 above MA200 - Bullish trend'
        # Bearish position (MA50 < MA200)
        else:
            signal = 'BEARISH'
            score = 30
            message = 'MA50 below MA200 - Bearish trend'
        
        self.analysis['golden_cross'] = {
            'status': signal,
            'signal': signal,
            'score': score,
            'message': message,
            'ma50': round(current_ma50, 2),
            'ma200': round(current_ma200, 2),
            'current_price': round(self.data['Close'].iloc[-1], 2)
        }
    
    def calculate_rsi(self, period: int = 14):
        """Calculate Relative Strength Index (RSI)"""
        delta = self.data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        self.data['RSI'] = rsi
        
        current_rsi = rsi.iloc[-1]
        
        # RSI Interpretation
        if current_rsi >= 70:
            signal = 'OVERBOUGHT'
            score = 20
            message = f'RSI {current_rsi:.1f} - Overbought (potential reversal)'
        elif current_rsi <= 30:
            signal = 'OVERSOLD'
            score = 80
            message = f'RSI {current_rsi:.1f} - Oversold (potential bounce)'
        elif current_rsi >= 50:
            signal = 'BULLISH'
            score = 60 + (current_rsi - 50) * 0.5
            message = f'RSI {current_rsi:.1f} - Bullish momentum'
        else:
            signal = 'BEARISH'
            score = 60 - (50 - current_rsi) * 0.5
            message = f'RSI {current_rsi:.1f} - Bearish momentum'
        
        self.analysis['rsi'] = {
            'value': round(current_rsi, 2),
            'signal': signal,
            'score': round(score, 1),
            'message': message
        }
    
    def calculate_macd(self):
        """Calculate MACD (Moving Average Convergence Divergence)"""
        exp1 = self.data['Close'].ewm(span=12, adjust=False).mean()
        exp2 = self.data['Close'].ewm(span=26, adjust=False).mean()
        
        macd = exp1 - exp2
        signal_line = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal_line
        
        self.data['MACD'] = macd
        self.data['MACD_Signal'] = signal_line
        self.data['MACD_Histogram'] = histogram
        
        current_macd = macd.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_hist = histogram.iloc[-1]
        prev_hist = histogram.iloc[-2]
        
        # MACD Interpretation
        if prev_hist <= 0 and current_hist > 0:
            signal = 'BULLISH_CROSSOVER'
            score = 85
            message = '📈 MACD Bullish Crossover - Strong buy signal'
        elif prev_hist >= 0 and current_hist < 0:
            signal = 'BEARISH_CROSSOVER'
            score = 15
            message = '📉 MACD Bearish Crossover - Strong sell signal'
        elif current_macd > current_signal and current_hist > 0:
            signal = 'BULLISH'
            score = 70
            message = 'MACD above signal line - Bullish'
        elif current_macd < current_signal and current_hist < 0:
            signal = 'BEARISH'
            score = 30
            message = 'MACD below signal line - Bearish'
        else:
            signal = 'NEUTRAL'
            score = 50
            message = 'MACD neutral'
        
        self.analysis['macd'] = {
            'macd': round(current_macd, 3),
            'signal_line': round(current_signal, 3),
            'histogram': round(current_hist, 3),
            'signal': signal,
            'score': score,
            'message': message
        }
    
    def calculate_bollinger_bands(self, period: int = 20, std_dev: int = 2):
        """Calculate Bollinger Bands"""
        sma = self.data['Close'].rolling(window=period).mean()
        std = self.data['Close'].rolling(window=period).std()
        
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        
        self.data['BB_Upper'] = upper_band
        self.data['BB_Middle'] = sma
        self.data['BB_Lower'] = lower_band
        
        current_price = self.data['Close'].iloc[-1]
        current_upper = upper_band.iloc[-1]
        current_lower = lower_band.iloc[-1]
        current_middle = sma.iloc[-1]
        
        # Calculate position within bands (0-100)
        band_position = ((current_price - current_lower) / (current_upper - current_lower)) * 100
        
        # Bollinger Bands Interpretation
        if current_price >= current_upper:
            signal = 'OVERBOUGHT'
            score = 25
            message = f'Price at upper band ({band_position:.1f}%) - Overbought'
        elif current_price <= current_lower:
            signal = 'OVERSOLD'
            score = 75
            message = f'Price at lower band ({band_position:.1f}%) - Oversold'
        elif band_position > 70:
            signal = 'APPROACHING_RESISTANCE'
            score = 40
            message = f'Price near upper band ({band_position:.1f}%) - Approaching resistance'
        elif band_position < 30:
            signal = 'APPROACHING_SUPPORT'
            score = 60
            message = f'Price near lower band ({band_position:.1f}%) - Approaching support'
        else:
            signal = 'NEUTRAL'
            score = 50
            message = f'Price at {band_position:.1f}% of band range - Neutral'
        
        self.analysis['bollinger_bands'] = {
            'current_price': round(current_price, 2),
            'upper_band': round(current_upper, 2),
            'middle_band': round(current_middle, 2),
            'lower_band': round(current_lower, 2),
            'band_position': round(band_position, 1),
            'signal': signal,
            'score': round(score, 1),
            'message': message
        }
    
    def analyze_volume_trend(self):
        """Analyze volume trends"""
        # Calculate average volumes
        avg_volume_20 = self.data['Volume'].rolling(window=20).mean()
        avg_volume_50 = self.data['Volume'].rolling(window=50).mean()
        
        current_volume = self.data['Volume'].iloc[-1]
        avg_volume_20_current = avg_volume_20.iloc[-1]
        avg_volume_50_current = avg_volume_50.iloc[-1]
        
        # Volume ratio
        volume_ratio_20 = (current_volume / avg_volume_20_current) if avg_volume_20_current > 0 else 1
        volume_ratio_50 = (current_volume / avg_volume_50_current) if avg_volume_50_current > 0 else 1
        
        # Price change
        price_change = self.data['Close'].iloc[-1] - self.data['Close'].iloc[-2]
        price_change_pct = (price_change / self.data['Close'].iloc[-2]) * 100
        
        # Volume Trend Interpretation
        if volume_ratio_20 > 2.0 and price_change > 0:
            signal = 'HIGH_VOLUME_RALLY'
            score = 85
            message = f'High volume rally ({volume_ratio_20:.1f}x avg) - Strong bullish'
        elif volume_ratio_20 > 2.0 and price_change < 0:
            signal = 'HIGH_VOLUME_SELLOFF'
            score = 15
            message = f'High volume selloff ({volume_ratio_20:.1f}x avg) - Strong bearish'
        elif volume_ratio_20 > 1.5:
            signal = 'ABOVE_AVERAGE'
            score = 65 if price_change > 0 else 35
            message = f'Above average volume ({volume_ratio_20:.1f}x) - Increased interest'
        elif volume_ratio_20 < 0.5:
            signal = 'LOW_VOLUME'
            score = 50
            message = f'Low volume ({volume_ratio_20:.1f}x avg) - Weak conviction'
        else:
            signal = 'NORMAL'
            score = 55 if price_change > 0 else 45
            message = f'Normal volume ({volume_ratio_20:.1f}x avg)'
        
        self.analysis['volume'] = {
            'current_volume': int(current_volume),
            'avg_volume_20d': int(avg_volume_20_current),
            'avg_volume_50d': int(avg_volume_50_current),
            'volume_ratio': round(volume_ratio_20, 2),
            'price_change_pct': round(price_change_pct, 2),
            'signal': signal,
            'score': round(score, 1),
            'message': message
        }
    
    def calculate_confidence_score(self):
        """Calculate overall confidence score (0-100) based on all 5 indicators"""
        scores = []
        weights = []
        
        # Extract scores from each indicator
        if 'golden_cross' in self.analysis:
            scores.append(self.analysis['golden_cross']['score'])
            weights.append(1.2)  # Higher weight for trend
        
        if 'rsi' in self.analysis:
            scores.append(self.analysis['rsi']['score'])
            weights.append(0.9)
        
        if 'macd' in self.analysis:
            scores.append(self.analysis['macd']['score'])
            weights.append(1.1)  # Higher weight for momentum
        
        if 'bollinger_bands' in self.analysis:
            scores.append(self.analysis['bollinger_bands']['score'])
            weights.append(0.8)
        
        if 'volume' in self.analysis:
            scores.append(self.analysis['volume']['score'])
            weights.append(1.0)
        
        # Calculate weighted average
        if scores:
            weighted_score = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
        else:
            weighted_score = 50
        
        # Determine overall signal
        if weighted_score >= 75:
            overall_signal = 'STRONG_BUY'
            recommendation = '🟢 STRONG BUY - Multiple bullish indicators aligned'
        elif weighted_score >= 60:
            overall_signal = 'BUY'
            recommendation = '🟢 BUY - Bullish trend with good momentum'
        elif weighted_score >= 45:
            overall_signal = 'NEUTRAL'
            recommendation = '🟡 NEUTRAL - Mixed signals, wait for clearer trend'
        elif weighted_score >= 30:
            overall_signal = 'SELL'
            recommendation = '🔴 SELL - Bearish trend developing'
        else:
            overall_signal = 'STRONG_SELL'
            recommendation = '🔴 STRONG SELL - Multiple bearish indicators aligned'
        
        self.analysis['confidence'] = {
            'score': round(weighted_score, 1),
            'signal': overall_signal,
            'recommendation': recommendation,
            'indicator_scores': {
                'Golden Cross': self.analysis.get('golden_cross', {}).get('score', 'N/A'),
                'RSI': self.analysis.get('rsi', {}).get('score', 'N/A'),
                'MACD': self.analysis.get('macd', {}).get('score', 'N/A'),
                'Bollinger Bands': self.analysis.get('bollinger_bands', {}).get('score', 'N/A'),
                'Volume': self.analysis.get('volume', {}).get('score', 'N/A')
            }
        }
    
    def run_analysis(self):
        """Run complete technical analysis"""
        print(f"\n{'='*60}")
        print(f"   TRADING ANALYZER - {self.ticker}")
        print(f"{'='*60}\n")
        
        if not self.fetch_data():
            return False
        
        print("\n🔄 Running technical analysis...\n")
        
        # Calculate all indicators
        self.calculate_moving_averages()
        self.detect_golden_cross()
        self.calculate_rsi()
        self.calculate_macd()
        self.calculate_bollinger_bands()
        self.analyze_volume_trend()
        self.calculate_confidence_score()
        
        return True
    
    def generate_report(self):
        """Generate professional analysis report"""
        if not self.analysis:
            print("No analysis data available. Run analysis first.")
            return
        
        report = f"""
{'='*60}
   PROFESSIONAL TECHNICAL ANALYSIS REPORT
{'='*60}

Ticker: {self.ticker}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Period: {self.period}
Current Price: ${self.data['Close'].iloc[-1]:.2f}

{'='*60}
   OVERALL CONFIDENCE SCORE
{'='*60}

Confidence Score: {self.analysis['confidence']['score']}/100
Signal: {self.analysis['confidence']['signal']}
{self.analysis['confidence']['recommendation']}

Individual Indicator Scores:
"""
        for indicator, score in self.analysis['confidence']['indicator_scores'].items():
            report += f"  • {indicator}: {score}\n"
        
        report += f"""
{'='*60}
   DETAILED INDICATOR ANALYSIS
{'='*60}

1. MOVING AVERAGE ANALYSIS (MA50/MA200)
   {'-'*56}
   {self.analysis['golden_cross']['message']}
   
   Current Price: ${self.analysis['golden_cross']['current_price']}
   MA50:  {self.analysis['golden_cross']['ma50'] if isinstance(self.analysis['golden_cross']['ma50'], str) else f"${self.analysis['golden_cross']['ma50']}"}
   MA200: {self.analysis['golden_cross']['ma200'] if isinstance(self.analysis['golden_cross']['ma200'], str) else f"${self.analysis['golden_cross']['ma200']}"}
   Score: {self.analysis['golden_cross']['score']}/100

2. RSI (RELATIVE STRENGTH INDEX)
   {'-'*56}
   {self.analysis['rsi']['message']}
   
   RSI Value: {self.analysis['rsi']['value']}
   Signal: {self.analysis['rsi']['signal']}
   Score: {self.analysis['rsi']['score']}/100

3. MACD (MOVING AVERAGE CONVERGENCE DIVERGENCE)
   {'-'*56}
   {self.analysis['macd']['message']}
   
   MACD: {self.analysis['macd']['macd']}
   Signal Line: {self.analysis['macd']['signal_line']}
   Histogram: {self.analysis['macd']['histogram']}
   Score: {self.analysis['macd']['score']}/100

4. BOLLINGER BANDS
   {'-'*56}
   {self.analysis['bollinger_bands']['message']}
   
   Current Price: ${self.analysis['bollinger_bands']['current_price']}
   Upper Band: ${self.analysis['bollinger_bands']['upper_band']}
   Middle Band: ${self.analysis['bollinger_bands']['middle_band']}
   Lower Band: ${self.analysis['bollinger_bands']['lower_band']}
   Position: {self.analysis['bollinger_bands']['band_position']}%
   Score: {self.analysis['bollinger_bands']['score']}/100

5. VOLUME TREND ANALYSIS
   {'-'*56}
   {self.analysis['volume']['message']}
   
   Current Volume: {self.analysis['volume']['current_volume']:,}
   20-Day Avg: {self.analysis['volume']['avg_volume_20d']:,}
   Volume Ratio: {self.analysis['volume']['volume_ratio']}x
   Price Change: {self.analysis['volume']['price_change_pct']:+.2f}%
   Score: {self.analysis['volume']['score']}/100

{'='*60}
   RISK DISCLAIMER
{'='*60}

This analysis is for educational purposes only and should not
be considered financial advice. Always do your own research and
consult with a qualified financial advisor before making any
investment decisions.

{'='*60}
"""
        print(report)
        return report


def main():
    """Main function to run the trading analyzer"""
    print("\n" + "="*60)
    print("   WELCOME TO TRADING ANALYZER")
    print("="*60)
    print("\nProfessional Stock Technical Analysis Tool")
    print("Features: MA Golden Cross, RSI, MACD, Bollinger Bands, Volume Analysis")
    print("\n" + "="*60 + "\n")
    
    while True:
        print("\nChoose data source:")
        print("1. Yahoo Finance (online)")
        print("2. Load from JSON file")
        print("3. Quit")
        
        choice = input("\nSelect option (1-3): ").strip()
        
        if choice == '3':
            print("\nThank you for using Trading Analyzer! 👋\n")
            break
        
        if choice not in ['1', '2']:
            print("⚠️  Please enter 1, 2, or 3.\n")
            continue
        
        # Online data from Yahoo Finance
        if choice == '1':
            ticker = input("Enter stock ticker (e.g., AAPL, MSFT, TSLA): ").strip()
            
            if not ticker:
                print("⚠️  Please enter a valid ticker symbol.\n")
                continue
            
            analyzer = TradingAnalyzer(ticker=ticker, period="6mo")
        
        # Load from JSON file
        else:
            data_file = input("Enter path to JSON file (e.g., data.json): ").strip()
            
            if not data_file:
                print("⚠️  Please enter a valid file path.\n")
                continue
            
            ticker = input("Enter stock ticker for this data (e.g., VWCE.DE): ").strip()
            
            if not ticker:
                print("⚠️  Please enter a valid ticker symbol.\n")
                continue
            
            analyzer = TradingAnalyzer(ticker=ticker, period="6mo", data_file=data_file)
        
        # Run analysis
        if analyzer.run_analysis():
            # Generate and display report
            analyzer.generate_report()
            
            # Ask if user wants to analyze another stock
            print("\n" + "="*60 + "\n")
            continue_prompt = input("Analyze another stock? (y/n): ").strip().lower()
            if continue_prompt not in ['y', 'yes']:
                print("\nThank you for using Trading Analyzer! 👋\n")
                break
            print()
        else:
            print("\n⚠️  Analysis failed. Please try another ticker.\n")


if __name__ == "__main__":
    main()
