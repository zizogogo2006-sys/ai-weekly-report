import google.generativeai as genai

def generate_analysis(api_key, data):
    genai.configure(api_key=api_key)
    
    model_names = ['gemini-2.5-pro', 'gemini-3-flash', 'gemini-2.5-flash']
    model = None
    
    prompt = f"""
    You are an elite quantitative analyst and trading strategist. 
    SKILL INJECTION: Apply "copywriting" principles (scannability, punchy headlines) and "stop-slop" (ban generic AI filler words).
    
    Please analyze the following QUANTITATIVE data and generate a comprehensive weekly report for {data['asset_name']}.
    
    Data Provided:
    1. Technical Indicators (Price, RSI, ATR, SMAs, 10-Year Seasonality):
    {data['price_data']}
    
    2. Intermarket Macro Data (DXY, Yields, Yield Curve Spread, Sector Rotation, VIX, Bitcoin):
    {data['intermarket_data']}
    
    3. Options Market Sentiment (Put/Call Ratio via ETF Proxy):
    {data['options_data']}
    
    4. Intraday Micro-Structure (VWAP, TWAP, IB, Quant Probabilities):
    {data['microstructure_data']}
    
    5. Raw CFTC Commitment of Traders (Institutional Positioning):
    {data['cftc_data']}
    
    6. High-Impact Macro Calendar this Week:
    {data['macro_calendar']}
    
    7. General Market News & Narratives:
    {data['market_news']}
    
    Your Task:
    Write a detailed, professional, yet engaging trading report based on the data above.
    Do NOT output raw markdown wrapping the whole thing like ```html. Just return raw HTML content that can be injected directly into our existing layout.
    
    CRITICAL UI CONSTRAINTS:
    - DO NOT wrap your entire response in a container div with a solid background. Our system provides a beautiful glassmorphism background. Your HTML must be transparent and inherit the parent's styling.
    - Ban the class `list-circle`. ALWAYS use `list-disc` for bullet points.
    - Use `space-y-8` for the main container to space out sections elegantly.
    - Use `<h1 class="text-4xl md:text-5xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-600 mb-8 tracking-tight">` for the main title.
    - Transform the Key Metrics (Price, Quant Probability, VWAP Dist, IB Range, Put/Call, Yield Curve) into 2-4 visually distinct "Data Cards" at the top of the report. Use `<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">` with translucent cards (e.g. `bg-white/5 border border-white/10 rounded-xl p-6 text-center shadow-lg backdrop-blur-sm transition-all hover:-translate-y-1 hover:shadow-xl hover:bg-white/10`).
    - Make the numbers in the Data Cards stand out with large white text, and use colored text (green/red) for the sub-labels.
    - For section headers, use clean `<h2 class="text-2xl font-bold text-blue-400 mt-8 mb-4">` (vary the colors slightly like cyan, purple, green).
    - For paragraphs, use `<p class="mb-4 text-slate-300 leading-relaxed">`. Do not center align the paragraphs, keep them left-aligned for readability.
    
    CRITICAL ANALYTICAL CONSTRAINTS:
    - Synthesize the Intraday Micro-Structure explicitly. Mention how today's IB Range compares to the 5-day and 60-day historical averages, and state the Quant Model's Long vs Short probabilities.
    - Reference if the price is extended from VWAP and TWAP.
    - Use the 14-Day ATR to provide exact, mathematically sound Stop-Loss and Take-Profit zones. Do not guess levels.
    - Reference the Yield Curve Spread (10Y-3M) as a macro health indicator (Inverted vs Normal).
    - Reference Sector Rotation (XLK vs XLU) to identify defensive vs offensive flows.
    - Reference the Put/Call Ratio to gauge hedging vs speculation.
    
    Use paragraphs (<p class="mb-4 text-slate-300">), lists (<ul class="list-disc pl-5 mb-4 text-slate-300">), and bold text where appropriate to make the report look premium. Rely on the hard numbers rather than just news narratives.
    """
    
    last_error = ""
    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            return response.text.replace("```html", "").replace("```", "").strip()
        except Exception as e:
            last_error = str(e)
            continue
            
    return f'<div class="bg-red-900 text-white p-4 rounded">Error calling Gemini API: {last_error}</div>'
