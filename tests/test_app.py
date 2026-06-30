import pytest
import sqlite3
import os
from app import app, init_db

@pytest.fixture
def client():
    app.config['TESTING'] = True
    
    if os.path.exists('reports.db'):
        os.remove('reports.db')
        
    init_db()
    
    with app.test_client() as client:
        yield client
        
    if os.path.exists('reports.db'):
        os.remove('reports.db')
        
    for f in ['static/NQ_weekly_report.html', 'static/ES_weekly_report.html', 'static/GC_weekly_report.html']:
        if os.path.exists(f):
            os.remove(f)

def test_index_route(client):
    rv = client.get('/')
    assert rv.status_code == 200
    assert b'<!DOCTYPE html>' in rv.data

def test_generate_missing_api_key(client):
    old_key = os.environ.get('GEMINI_API_KEY')
    if old_key:
        del os.environ['GEMINI_API_KEY']
        
    rv = client.post('/generate', json={"asset": "NQ"})
    assert rv.status_code == 400
    assert b'API Key is required' in rv.data
    
    if old_key:
        os.environ['GEMINI_API_KEY'] = old_key

def test_generate_invalid_asset(client):
    rv = client.post('/generate', json={"asset": "XYZ", "api_key": "test_key"})
    assert rv.status_code == 400
    assert b'Valid asset' in rv.data

def test_generate_success_mocked(client, mocker):
    mock_fetch = mocker.patch('app.fetch_all_data')
    mock_fetch.return_value = {
        'asset_name': 'Nasdaq 100 Test',
        'price_data': 'Mocked Price',
        'intermarket_data': 'Mocked Intermarket',
        'cftc_data': 'Mocked CFTC',
        'macro_calendar': 'Mocked Macro',
        'market_news': 'Mocked News',
        'options_data': 'Mocked Options',
        'microstructure_data': 'Mocked Micro'
    }
    
    mock_ai = mocker.patch('app.generate_analysis')
    mock_ai.return_value = '<div id="mocked">Mocked Analysis</div>'
    
    rv = client.post('/generate', json={"asset": "NQ", "api_key": "test_key"})
    assert rv.status_code == 200
    
    json_data = rv.get_json()
    assert json_data['success'] is True
    assert json_data['cached'] is False
    assert '<div id="mocked">Mocked Analysis</div>' in json_data['html_content']
    
    rv2 = client.post('/generate', json={"asset": "NQ", "api_key": "test_key"})
    json_data2 = rv2.get_json()
    assert json_data2['cached'] is True
    assert mock_fetch.call_count == 1
    assert mock_ai.call_count == 1
