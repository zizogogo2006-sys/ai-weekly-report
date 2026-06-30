import os
import time
import sqlite3
import argparse
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from data_fetcher import fetch_all_data
from ai_analyzer import generate_analysis

load_dotenv()
app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('reports.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS cache
                 (asset TEXT PRIMARY KEY, html TEXT, timestamp REAL)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    api_key = data.get('api_key') or os.getenv('GEMINI_API_KEY')
    asset = data.get('asset')
    
    if not api_key:
        return jsonify({"error": "API Key is required"}), 400
    if not asset or asset not in ['GC', 'NQ', 'ES']:
        return jsonify({"error": "Valid asset (GC, NQ, ES) is required"}), 400
        
    cache_exp = int(os.getenv('CACHE_EXPIRATION', 3600))
    conn = sqlite3.connect('reports.db')
    c = conn.cursor()
    c.execute("SELECT html, timestamp FROM cache WHERE asset=?", (asset,))
    row = c.fetchone()
    
    if row and (time.time() - row[1]) < cache_exp:
        final_report = row[0]
        report_filename = f"static/{asset}_weekly_report.html"
        os.makedirs('static', exist_ok=True)
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(final_report)
        conn.close()
        return jsonify({"success": True, "report_url": f"/{report_filename}", "html_content": final_report, "cached": True})

    try:
        raw_data = fetch_all_data(asset)
    except Exception as e:
        return jsonify({"error": f"Failed to fetch data: {str(e)}"}), 500
        
    try:
        report_html = generate_analysis(api_key, raw_data)
    except Exception as e:
        return jsonify({"error": f"Failed to generate analysis: {str(e)}"}), 500
        
    with open('templates/report_template.html', 'r', encoding='utf-8') as f:
        template_str = f.read()
        
    tv_symbol_map = {
        'GC': 'COMEX:GC1!',
        'NQ': 'CME_MINI:NQ1!',
        'ES': 'CME_MINI:ES1!'
    }
        
    final_report = template_str.replace("{{ REPORT_CONTENT }}", report_html)
    final_report = final_report.replace("{{ ASSET_NAME }}", raw_data['asset_name'])
    final_report = final_report.replace("{{ TV_SYMBOL }}", tv_symbol_map.get(asset, 'CME_MINI:ES1!'))
    
    c.execute("INSERT OR REPLACE INTO cache (asset, html, timestamp) VALUES (?, ?, ?)", 
              (asset, final_report, time.time()))
    conn.commit()
    conn.close()
    
    report_filename = f"static/{asset}_weekly_report.html"
    os.makedirs('static', exist_ok=True)
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write(final_report)
        
    return jsonify({
        "success": True, 
        "report_url": f"/{report_filename}",
        "html_content": final_report,
        "cached": False
    })

def run_headless(asset):
    print(f"[*] Running Headless Open-Report for {asset}...")
    api_key = os.getenv('GEMINI_API_KEY')
    webhook = os.getenv('DISCORD_WEBHOOK_URL')
    
    if not api_key:
        print("[!] Error: GEMINI_API_KEY not found in .env")
        return
        
    raw_data = fetch_all_data(asset)
    print(f"[*] Data fetched for {asset}. Generating analysis...")
    report_html = generate_analysis(api_key, raw_data)
    
    if webhook:
        print("[*] Posting summary to Discord...")
        payload = {
            "content": f"**Open-Report Alert: {asset}**\n\nNew Quantitative Analysis has been generated. Run the local server to view the full HTML report."
        }
        requests.post(webhook, json=payload)
        
    print("[+] Headless run complete.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Open-Report Platform")
    parser.add_argument('--discord', type=str, help='Run headless and post to Discord for a specific asset (GC, NQ, ES)')
    args = parser.parse_args()
    
    if args.discord:
        run_headless(args.discord)
    else:
        app.run(debug=True, port=5000)
