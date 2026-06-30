import yfinance as yf
import requests
import json
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET
import time
import random
import pandas as pd
import io

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0'
]

ASSET_MAP = {
    'GC': {'ticker': 'GC=F', 'name': 'Gold', 'cftc_name': 'GOLD', 'etf_proxy': 'GLD'},
    'NQ': {'ticker': 'NQ=F', 'name': 'Nasdaq 100', 'cftc_name': 'NASDAQ-100', 'etf_proxy': 'QQQ'},
    'ES': {'ticker': 'ES=F', 'name': 'S&P 500', 'cftc_name': 'S&P 500', 'etf_proxy': 'SPY'}
}

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def calculate_atr(hist, period=14):
    high_low = hist['High'] - hist['Low']
    high_close = (hist['High'] - hist['Close'].shift()).abs()
    low_close = (hist['Low'] - hist['Close'].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    return true_range.rolling(period).mean()

def get_seasonality(hist):
    try:
        current_month = datetime.now().month
        monthly_data = hist['Close'].resample('ME').last()
        monthly_returns = monthly_data.pct_change()
        month_returns = monthly_returns[monthly_returns.index.month == current_month].dropna()
        if len(month_returns) == 0:
            return "Seasonality unavailable."
        win_rate = (month_returns > 0).sum() / len(month_returns) * 100
        avg_ret = month_returns.mean() * 100
        return f"{datetime.now().strftime('%B')} Historical Win-Rate: {win_rate:.1f}% (Avg Return: {avg_ret:.2f}%) over {len(month_returns)} years."
    except:
        return "Seasonality unavailable."

def get_price_data(asset):
    ticker = ASSET_MAP[asset]['ticker']
    stock = yf.Ticker(ticker)
    hist = stock.history(period="10y")
    if hist.empty:
        return "No price data found."
    
    current_price = hist['Close'].iloc[-1]
    last_week_price = hist['Close'].iloc[-6] if len(hist) >= 6 else hist['Close'].iloc[0]
    weekly_change = ((current_price - last_week_price) / last_week_price) * 100
    
    rsi_14 = calculate_rsi(hist['Close']).iloc[-1]
    sma_50 = hist['Close'].rolling(window=50).mean().iloc[-1]
    sma_200 = hist['Close'].rolling(window=200).mean().iloc[-1]
    atr_14 = calculate_atr(hist).iloc[-1]
    seasonality = get_seasonality(hist)
    
    return f"Current Price: {current_price:.2f} (Weekly Change: {weekly_change:.2f}%)\nRSI (14): {rsi_14:.2f}\n14-Day ATR: {atr_14:.2f}\n50-Day SMA: {sma_50:.2f}\n200-Day SMA: {sma_200:.2f}\nSeasonality: {seasonality}"

def get_intermarket_data():
    tickers = {'DXY (US Dollar)': 'DX-Y.NYB', 'US 10Y Yield': '^TNX', 'US 3M Yield': '^IRX', 'VIX (Volatility)': '^VIX', 'Bitcoin (Liquidity Proxy)': 'BTC-USD', 'XLK (Tech Sector)': 'XLK', 'XLU (Utilities Sector)': 'XLU'}
    data = {}
    for name, symbol in tickers.items():
        try:
            hist = yf.Ticker(symbol).history(period="1mo")
            if not hist.empty:
                cp = hist['Close'].iloc[-1]
                wp = hist['Close'].iloc[-6] if len(hist) >= 6 else hist['Close'].iloc[0]
                wchg = ((cp - wp) / wp) * 100
                data[name] = {'price': cp, 'change': wchg}
        except:
            pass
            
    output = []
    for k in ['DXY (US Dollar)', 'US 10Y Yield', 'VIX (Volatility)', 'Bitcoin (Liquidity Proxy)']:
        if k in data:
            output.append(f"{k}: {data[k]['price']:.2f} (Weekly Change: {data[k]['change']:.2f}%)")
            
    if 'US 10Y Yield' in data and 'US 3M Yield' in data:
        spread = data['US 10Y Yield']['price'] - data['US 3M Yield']['price']
        status = "Inverted (Recession Warning)" if spread < 0 else "Normal/Steepening"
        output.append(f"Yield Curve Spread (10Y-3M): {spread:.2f} bps ({status})")
        
    if 'XLK (Tech Sector)' in data and 'XLU (Utilities Sector)' in data:
        xlk_chg = data['XLK (Tech Sector)']['change']
        xlu_chg = data['XLU (Utilities Sector)']['change']
        rotation = "Risk-On (Offense Leading)" if xlk_chg > xlu_chg else "Risk-Off (Defense Leading)"
        output.append(f"Sector Rotation: {rotation} -> Tech (XLK) {xlk_chg:.2f}% vs Utilities (XLU) {xlu_chg:.2f}%")
        
    return "\n".join(output) if output else "Intermarket data unavailable."

def get_options_data(asset):
    proxy = ASSET_MAP[asset]['etf_proxy']
    try:
        tkr = yf.Ticker(proxy)
        dates = tkr.options
        if not dates: return "Options data unavailable."
        
        opt = tkr.option_chain(dates[0])
        calls = opt.calls['volume'].sum()
        puts = opt.puts['volume'].sum()
        
        if calls > 0:
            pc_ratio = puts / calls
            sentiment = "Extreme Fear (Heavy Hedging)" if pc_ratio > 1.2 else "Extreme Greed (Speculative)" if pc_ratio < 0.7 else "Neutral/Balanced"
            return f"ETF Proxy ({proxy}) Put/Call Ratio: {pc_ratio:.2f} - {sentiment}"
        return "Options volume data unavailable."
    except Exception as e:
        return f"Error fetching options: {e}"

def get_intraday_microstructure(asset):
    import pandas as pd
    import numpy as np
    proxy = ASSET_MAP[asset]['etf_proxy']
    try:
        df = yf.Ticker(proxy).history(period="60d", interval="5m")
        if df.empty: return "Intraday data unavailable."
        
        df['Date'] = df.index.date
        df['Time'] = df.index.time
        
        first_hour = df[(df['Time'] >= pd.to_datetime('09:30').time()) & (df['Time'] <= pd.to_datetime('10:30').time())]
        ib_ranges = first_hour.groupby('Date')[['High', 'Low']].apply(lambda x: x['High'].max() - x['Low'].min())
        
        hist_avg_ib = ib_ranges.mean()
        week_avg_ib = ib_ranges.tail(5).mean()
        today_ib_range = ib_ranges.iloc[-1]
        today_ib_high = first_hour[first_hour['Date'] == df['Date'].iloc[-1]]['High'].max()
        today_ib_low = first_hour[first_hour['Date'] == df['Date'].iloc[-1]]['Low'].min()
        
        today_df = df[df['Date'] == df['Date'].iloc[-1]].copy()
        if today_df.empty: return "Today's intraday data unavailable."
        
        df['cum_vol'] = df.groupby('Date')['Volume'].cumsum()
        df['pv'] = df['Close'] * df['Volume']
        df['cum_pv'] = df.groupby('Date')['pv'].cumsum()
        df['vwap'] = df['cum_pv'] / df['cum_vol']
        
        today_df = df[df['Date'] == df['Date'].iloc[-1]].copy()
        if today_df.empty: return "Today's intraday data unavailable."
        
        today_vwap = today_df['vwap'].iloc[-1]
        today_twap = today_df['Close'].mean()
        current_price = today_df['Close'].iloc[-1]
        
        vwap_dist = ((current_price / today_vwap) - 1) * 100
        twap_dist = ((current_price / today_twap) - 1) * 100
        
        daily_open = df.groupby('Date')['Open'].first()
        daily_close = df.groupby('Date')['Close'].last()
        daily_green = daily_close > daily_open
        
        df['IB_High'] = df['Date'].map(first_hour.groupby('Date')['High'].max())
        df['IB_Low'] = df['Date'].map(first_hour.groupby('Date')['Low'].min())
        
        cond_above_ib = current_price > today_ib_high
        cond_below_ib = current_price < today_ib_low
        cond_above_vwap = current_price > today_vwap
        
        long_prob, short_prob = 50.0, 50.0
        
        if cond_above_ib:
            ib_break_days = df[df['High'] > df['IB_High']]['Date'].unique()
            if len(ib_break_days) > 0:
                green_breaks = sum(1 for d in ib_break_days if daily_green.get(d, False))
                long_prob = (green_breaks / len(ib_break_days)) * 100
                short_prob = 100 - long_prob
        elif cond_below_ib:
            ib_break_days = df[df['Low'] < df['IB_Low']]['Date'].unique()
            if len(ib_break_days) > 0:
                red_breaks = sum(1 for d in ib_break_days if not daily_green.get(d, True))
                short_prob = (red_breaks / len(ib_break_days)) * 100
                long_prob = 100 - short_prob
        else:
            if cond_above_vwap:
                vwap_days = df[df['Close'] > df['vwap']]['Date'].unique()
                if len(vwap_days) > 0:
                    green_vwap = sum(1 for d in vwap_days if daily_green.get(d, False))
                    long_prob = (green_vwap / len(vwap_days)) * 100
                    short_prob = 100 - long_prob
            else:
                vwap_days = df[df['Close'] < df['vwap']]['Date'].unique()
                if len(vwap_days) > 0:
                    red_vwap = sum(1 for d in vwap_days if not daily_green.get(d, True))
                    short_prob = (red_vwap / len(vwap_days)) * 100
                    long_prob = 100 - short_prob
        
        output = [
            f"--- Intraday Micro-Structure ({proxy}) ---",
            f"VWAP: {today_vwap:.2f} (Dist: {vwap_dist:.2f}%)",
            f"TWAP: {today_twap:.2f} (Dist: {twap_dist:.2f}%)",
            f"IB High: {today_ib_high:.2f} | IB Low: {today_ib_low:.2f}",
            f"Today's IB Range: {today_ib_range:.2f}",
            f"5-Day Avg IB Range: {week_avg_ib:.2f} | 60-Day Hist Avg IB: {hist_avg_ib:.2f}",
            f"Empirical Probability (60-Day Backtest) -> LONG: {long_prob:.1f}% | SHORT: {short_prob:.1f}%"
        ]
        return "\n".join(output)
        
    except Exception as e:
        return f"Error fetching intraday microstructure: {e}"

def get_cftc_data(asset):
    cftc_name = ASSET_MAP[asset]['cftc_name']
    url = 'https://www.cftc.gov/dea/newcot/deafut.txt'
    try:
        r = requests.get(url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10)
        df = pd.read_csv(io.StringIO(r.text), header=None, low_memory=False)
        asset_df = df[df[0].str.contains(cftc_name, na=False, case=False)]
        if asset_df.empty:
            return "CFTC COT Data not found for this asset."
            
        row = asset_df.iloc[0]
        nc_long = int(row[7])
        nc_short = int(row[8])
        c_long = int(row[11])
        c_short = int(row[12])
        
        nc_net = nc_long - nc_short
        c_net = c_long - c_short
        
        return f"Speculators (Non-Commercial): Net {'Long' if nc_net > 0 else 'Short'} by {abs(nc_net):,} contracts (Longs: {nc_long:,} | Shorts: {nc_short:,})\nHedgers (Commercial): Net {'Long' if c_net > 0 else 'Short'} by {abs(c_net):,} contracts (Longs: {c_long:,} | Shorts: {c_short:,})"
    except Exception as e:
        return f"Error parsing CFTC data: {e}"

def get_macro_news():
    try:
        url = "https://nfs.faireconomy.media/ff_calendar_thisweek.xml"
        response = requests.get(url, headers={'User-Agent': random.choice(USER_AGENTS)}, timeout=10)
        root = ET.fromstring(response.content)
        events = []
        for event in root.findall('event'):
            impact = event.find('impact').text
            if impact == 'High':
                title = event.find('title').text
                country = event.find('country').text
                date = event.find('date').text
                events.append(f"{date} - {country}: {title}")
        return "\n".join(events) if events else "No high impact macro news this week."
    except Exception as e:
        return f"Could not fetch macro calendar: {e}"

def get_google_news(query, max_results=5):
    try:
        encoded_query = requests.utils.quote(query)
        url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
        response = requests.get(url, timeout=10)
        root = ET.fromstring(response.content)
        events = []
        for item in root.findall('.//item')[:max_results]:
            title = item.find('title').text if item.find('title') is not None else ""
            events.append(f"- {title}")
        return "\n".join(events) if events else "No recent news found."
    except Exception as e:
        return f"Could not retrieve news data for query '{query}'. (Error: {e})"

def fetch_all_data(asset):
    name = ASSET_MAP[asset]['name']
    
    price = get_price_data(asset)
    intermarket = get_intermarket_data()
    cftc = get_cftc_data(asset)
    macro = get_macro_news()
    general_news = get_google_news(f"{name} market outlook analysis")
    options = get_options_data(asset)
    microstructure = get_intraday_microstructure(asset)
    
    return {
        "asset_name": name,
        "price_data": price,
        "intermarket_data": intermarket,
        "cftc_data": cftc,
        "macro_calendar": macro,
        "market_news": general_news,
        "options_data": options,
        "microstructure_data": microstructure
    }
