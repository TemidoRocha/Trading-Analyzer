# visualizer.py

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


def generate_ma_chart(data, window_size):
    data['MA'] = data['Close'].rolling(window=window_size).mean()
    plt.figure(figsize=(14, 7))
    plt.plot(data['Date'], data['Close'], label='Close Price')
    plt.plot(data['Date'], data['MA'], label=f'MA {window_size} days')
    plt.title('MA Chart')
    plt.xlabel('Date')
    plt.ylabel('Price')
    plt.legend()
    plt.show()


def generate_bollinger_bands(data, window_size, num_sd):
    data['MA'] = data['Close'].rolling(window=window_size).mean()
    data['Upper Band'] = data['MA'] + (data['Close'].rolling(window=window_size).std() * num_sd)
    data['Lower Band'] = data['MA'] - (data['Close'].rolling(window=window_size).std() * num_sd)

    plt.figure(figsize=(14, 7))
    plt.plot(data['Date'], data['Close'], label='Close Price')
    plt.plot(data['Date'], data['Upper Band'], label='Upper Bollinger Band', linestyle='--')
    plt.plot(data['Date'], data['Lower Band'], label='Lower Bollinger Band', linestyle='--')
    plt.title('Bollinger Bands Visualization')
    plt.xlabel('Date')
    plt.ylabel('Price')
    plt.legend()
    plt.show() 


def complete_analysis_dashboard(data):
    plt.figure(figsize=(14, 7))
    plt.subplot(2, 1, 1)
    plt.plot(data['Date'], data['Close'], label='Close Price')
    plt.title('Complete Analysis Dashboard')
    plt.xlabel('Date')
    plt.ylabel('Price')
    plt.legend() 

    plt.subplot(2, 1, 2)
    data['MA'] = data['Close'].rolling(window=20).mean()
    plt.plot(data['Date'], data['MA'], label='MA 20 days')
    plt.title('MA Chart')
    plt.xlabel('Date')
    plt.ylabel('Price')
    plt.legend()
    plt.tight_layout()
    plt.show()