import pytest
import pandas as pd
from data_fetcher import fetch_all_data, get_price_data, ASSET_MAP

def test_asset_map_contains_required_keys():
    assert 'NQ' in ASSET_MAP
    assert 'ES' in ASSET_MAP
    assert 'GC' in ASSET_MAP
    
    assert ASSET_MAP['NQ']['ticker'] == 'NQ=F'
    assert ASSET_MAP['NQ']['etf_proxy'] == 'QQQ'

def test_fetch_all_data_structure(mocker):
    mocker.patch('data_fetcher.get_price_data', return_value="Mocked Price")
    mocker.patch('data_fetcher.get_intermarket_data', return_value="Mocked Intermarket")
    mocker.patch('data_fetcher.get_cftc_data', return_value="Mocked CFTC")
    mocker.patch('data_fetcher.get_macro_news', return_value="Mocked Macro")
    mocker.patch('data_fetcher.get_google_news', return_value="Mocked News")
    mocker.patch('data_fetcher.get_options_data', return_value="Mocked Options")
    mocker.patch('data_fetcher.get_intraday_microstructure', return_value="Mocked Micro")
    
    data = fetch_all_data("NQ")
    
    assert isinstance(data, dict)
    assert data['asset_name'] == 'Nasdaq 100'
    assert data['price_data'] == 'Mocked Price'
    assert data['cftc_data'] == 'Mocked CFTC'

def test_get_price_data_empty(mocker):
    mock_ticker = mocker.patch('yfinance.Ticker')
    mock_ticker.return_value.history.return_value = pd.DataFrame()
    
    result = get_price_data("NQ")
    assert result == "No price data found."
