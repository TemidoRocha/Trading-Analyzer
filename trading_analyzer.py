"""
Trading Analyzer - Professional Stock Analysis Tool
Features: MA Golden Cross, RSI, MACD, Bollinger Bands, Volume Analysis, Confidence Scoring
"""

import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
from copy import deepcopy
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
        self.datasets = {}
        self.analysis = {}
        self.timeframe_analysis = {}
        self.timeframe_comparison = {}
        
    def fetch_data(self):
        """Fetch or load historical stock data"""
        # Try loading from JSON if file is provided
        if self.data_file:
            loaded = self.load_from_json()
            if loaded and self.data is not None and not self.data.empty:
                self.datasets = {'custom': self.data.copy()}
            return loaded
        
        # Otherwise fetch from yfinance
        try:
            stock = yf.Ticker(self.ticker)
            data_5y = stock.history(period="5y")

            if data_5y.empty:
                raise ValueError(f"No data found for ticker: {self.ticker}")

            # Keep only rows with complete core OHLCV values.
            data_5y = data_5y[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()

            if data_5y.empty:
                raise ValueError(f"No valid OHLCV data found for ticker: {self.ticker}")

            end_date = data_5y.index.max()
            one_year_cutoff = end_date - pd.DateOffset(years=1)
            data_1y = data_5y[data_5y.index >= one_year_cutoff].copy()

            # Fallback in case the index is irregular and date filtering returns too few rows.
            if len(data_1y) < 120:
                data_1y = data_5y.tail(252).copy()

            self.datasets = {
                '1y': data_1y,
                '5y': data_5y
            }
            self.data = data_5y

            print(f"✓ Successfully fetched data for {self.ticker}")
            print(f"  1Y bars: {len(data_1y)}")
            print(f"  5Y bars: {len(data_5y)}")
            return True
        except Exception as e:
            print(f"✗ Error fetching data: {e}")
            return False

    def run_indicator_suite(self):
        """Run all technical indicators on self.data and write results into self.analysis"""
        self.calculate_moving_averages()
        self.detect_golden_cross()
        self.calculate_rsi()
        self.calculate_macd()
        self.calculate_bollinger_bands()
        self.analyze_volume_trend()
        self.calculate_confidence_score()

    def compare_timeframes(self):
        """Compare 1Y and 5Y analyses to detect alignment/divergence."""
        if '1y' not in self.timeframe_analysis or '5y' not in self.timeframe_analysis:
            self.timeframe_comparison = {}
            return

        short_term = self.timeframe_analysis['1y']
        long_term = self.timeframe_analysis['5y']

        short_score = short_term.get('confidence', {}).get('score', 50)
        long_score = long_term.get('confidence', {}).get('score', 50)
        score_delta = round(short_score - long_score, 1)

        short_trend = short_term.get('golden_cross', {}).get('signal', 'NEUTRAL')
        long_trend = long_term.get('golden_cross', {}).get('signal', 'NEUTRAL')

        bullish_set = {'GOLDEN_CROSS', 'BULLISH'}
        bearish_set = {'DEATH_CROSS', 'BEARISH'}

        if short_trend in bullish_set and long_trend in bullish_set:
            trend_alignment = 'ALIGNED_BULLISH'
            trend_message = 'Short and long-term trends are both bullish.'
        elif short_trend in bearish_set and long_trend in bearish_set:
            trend_alignment = 'ALIGNED_BEARISH'
            trend_message = 'Short and long-term trends are both bearish.'
        else:
            trend_alignment = 'DIVERGENT'
            trend_message = 'Short and long-term trend signals are diverging.'

        if score_delta >= 10:
            momentum_message = '1Y confidence is materially above 5Y: momentum is improving versus long-term baseline.'
        elif score_delta <= -10:
            momentum_message = '1Y confidence is materially below 5Y: momentum is weakening versus long-term baseline.'
        else:
            momentum_message = '1Y and 5Y confidence scores are broadly consistent.'

        short_conf_signal = short_term.get('confidence', {}).get('signal', 'NEUTRAL')
        long_conf_signal = long_term.get('confidence', {}).get('signal', 'NEUTRAL')
        bullish_conf_set = {'BUY', 'STRONG_BUY'}

        if (
            trend_alignment == 'ALIGNED_BULLISH'
            and short_conf_signal in bullish_conf_set
            and long_conf_signal in bullish_conf_set
        ):
            final_signal = 'BUY'
            final_signal_message = 'Both 1Y and 5Y are bullish: favor long setups.'
        else:
            final_signal = 'NEUTRAL'
            final_signal_message = 'Timeframes are not both bullish: wait for stronger alignment.'

        self.timeframe_comparison = {
            'short_term_score': short_score,
            'long_term_score': long_score,
            'score_delta': score_delta,
            'short_term_trend': short_trend,
            'long_term_trend': long_trend,
            'trend_alignment': trend_alignment,
            'trend_message': trend_message,
            'momentum_message': momentum_message,
            'final_signal': final_signal,
            'final_signal_message': final_signal_message
        }
    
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

        self.timeframe_analysis = {}

        # Analyze each available timeframe.
        for timeframe_label, timeframe_data in self.datasets.items():
            self.data = timeframe_data.copy()
            self.analysis = {}
            self.run_indicator_suite()
            self.timeframe_analysis[timeframe_label] = deepcopy(self.analysis)

        # Keep backward compatibility for any consumer that expects self.analysis.
        if '1y' in self.timeframe_analysis:
            self.analysis = deepcopy(self.timeframe_analysis['1y'])
            self.data = self.datasets['1y']
        elif '5y' in self.timeframe_analysis:
            self.analysis = deepcopy(self.timeframe_analysis['5y'])
            self.data = self.datasets['5y']
        elif 'custom' in self.timeframe_analysis:
            self.analysis = deepcopy(self.timeframe_analysis['custom'])
            self.data = self.datasets['custom']

        self.compare_timeframes()
        
        return True

    def build_timeframe_report(self, timeframe_label: str, analysis_data: dict, timeframe_data: pd.DataFrame):
        """Build report section for a single timeframe."""
        current_price = timeframe_data['Close'].iloc[-1]

        section = f"""
{'='*60}
   TIMEFRAME: {timeframe_label.upper()}
{'='*60}

Current Price: ${current_price:.2f}

Confidence Score: {analysis_data['confidence']['score']}/100
Signal: {analysis_data['confidence']['signal']}
{analysis_data['confidence']['recommendation']}

Individual Indicator Scores:
"""
        for indicator, score in analysis_data['confidence']['indicator_scores'].items():
            section += f"  • {indicator}: {score}\n"

        section += f"""

1. MOVING AVERAGE ANALYSIS (MA50/MA200)
   {'-'*56}
   {analysis_data['golden_cross']['message']}
   
   Current Price: ${analysis_data['golden_cross']['current_price']}
   MA50:  {analysis_data['golden_cross']['ma50'] if isinstance(analysis_data['golden_cross']['ma50'], str) else f"${analysis_data['golden_cross']['ma50']}"}
   MA200: {analysis_data['golden_cross']['ma200'] if isinstance(analysis_data['golden_cross']['ma200'], str) else f"${analysis_data['golden_cross']['ma200']}"}
   Score: {analysis_data['golden_cross']['score']}/100

2. RSI (RELATIVE STRENGTH INDEX)
   {'-'*56}
   {analysis_data['rsi']['message']}
   
   RSI Value: {analysis_data['rsi']['value']}
   Signal: {analysis_data['rsi']['signal']}
   Score: {analysis_data['rsi']['score']}/100

3. MACD (MOVING AVERAGE CONVERGENCE DIVERGENCE)
   {'-'*56}
   {analysis_data['macd']['message']}
   
   MACD: {analysis_data['macd']['macd']}
   Signal Line: {analysis_data['macd']['signal_line']}
   Histogram: {analysis_data['macd']['histogram']}
   Score: {analysis_data['macd']['score']}/100

4. BOLLINGER BANDS
   {'-'*56}
   {analysis_data['bollinger_bands']['message']}
   
   Current Price: ${analysis_data['bollinger_bands']['current_price']}
   Upper Band: ${analysis_data['bollinger_bands']['upper_band']}
   Middle Band: ${analysis_data['bollinger_bands']['middle_band']}
   Lower Band: ${analysis_data['bollinger_bands']['lower_band']}
   Position: {analysis_data['bollinger_bands']['band_position']}%
   Score: {analysis_data['bollinger_bands']['score']}/100

5. VOLUME TREND ANALYSIS
   {'-'*56}
   {analysis_data['volume']['message']}
   
   Current Volume: {analysis_data['volume']['current_volume']:,}
   20-Day Avg: {analysis_data['volume']['avg_volume_20d']:,}
   Volume Ratio: {analysis_data['volume']['volume_ratio']}x
   Price Change: {analysis_data['volume']['price_change_pct']:+.2f}%
   Score: {analysis_data['volume']['score']}/100
"""
        return section
    
    def generate_report(self):
        """Generate professional analysis report"""
        if not self.timeframe_analysis and not self.analysis:
            print("No analysis data available. Run analysis first.")
            return

        # Fallback compatibility for any path that still populates self.analysis only.
        if not self.timeframe_analysis and self.analysis and self.data is not None:
            self.timeframe_analysis = {'custom': deepcopy(self.analysis)}
            self.datasets = {'custom': self.data.copy()}

        timeframe_keys = []
        if '1y' in self.timeframe_analysis:
            timeframe_keys.append('1y')
        if '5y' in self.timeframe_analysis:
            timeframe_keys.append('5y')
        for key in self.timeframe_analysis.keys():
            if key not in timeframe_keys:
                timeframe_keys.append(key)

        report = f"""
{'='*60}
   PROFESSIONAL TECHNICAL ANALYSIS REPORT
{'='*60}

Ticker: {self.ticker}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        if '1y' in self.timeframe_analysis and '5y' in self.timeframe_analysis and self.timeframe_comparison:
            comparison = self.timeframe_comparison
            report += f"""
Periods Analyzed: 1Y and 5Y

{'='*60}
    CROSS-TIMEFRAME EVALUATION (1Y vs 5Y)
{'='*60}

1Y Confidence: {comparison['short_term_score']}/100
5Y Confidence: {comparison['long_term_score']}/100
Delta (1Y - 5Y): {comparison['score_delta']:+.1f}

1Y MA Trend: {comparison['short_term_trend']}
5Y MA Trend: {comparison['long_term_trend']}
Alignment: {comparison['trend_alignment']}
Final Signal: {comparison['final_signal']}

{comparison['trend_message']}
{comparison['momentum_message']}
{comparison['final_signal_message']}
"""
        else:
            period_text = ', '.join(k.upper() for k in timeframe_keys)
            report += f"Periods Analyzed: {period_text}\n"

        for timeframe_label in timeframe_keys:
            report += self.build_timeframe_report(
                timeframe_label,
                self.timeframe_analysis[timeframe_label],
                self.datasets[timeframe_label]
            )
        
        report += f"""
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
    print("Online mode automatically analyzes both 1Y and 5Y timeframes")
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
            
            analyzer = TradingAnalyzer(ticker=ticker)
        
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
