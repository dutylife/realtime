import os
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime

TOKEN = os.getenv('TELEGRAM_TOKEN')
# 將 GitHub Secrets 裡的兩個 ID 用逗號切開，變成一個列表
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID').split(',')

# 你的監控清單 (可隨時增減)
WATCH_STOCKS = {
    '2330': '台積電', 
    '2344': '華邦電', 
    '2409': '友達', 
    '2615': '萬海', 
    '3231': '緯創'
}

def send_telegram(message):
    url = f'https://api.telegram.org/bot{TOKEN}/sendMessage'
    
    # 針對列表中的每一個 ID (個人與群組) 輪流發送
    for chat_id in CHAT_IDS:
        chat_id = chat_id.strip() # 清除多餘的空白
        if not chat_id: 
            continue
        
        payload = {'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'}
        try:
            requests.post(url, data=payload, timeout=10)
            print(f"✅ 成功發送警報至: {chat_id}")
        except Exception as e:
            print(f"❌ 發送給 {chat_id} 失敗: {e}")

def main():
    print("🚀 啟動盤中單次掃描...")
    tickers = [f"{code}.TW" for code in WATCH_STOCKS.keys()]
    try:
        data = yf.download(tickers, period="1d", interval="1m", group_by='ticker', progress=False)
        alerts = []
        for code, name in WATCH_STOCKS.items():
            ticker = f"{code}.TW"
            if ticker not in data or data[ticker].empty: 
                continue
            
            df = data[ticker].dropna()
            if df.empty: 
                continue
            
            current_price = float(df['Close'].iloc[-1])
            open_price = float(df['Open'].iloc[0])
            volume_lots = int(df['Volume'].sum() / 1000)
            percent_change = ((current_price - open_price) / open_price) * 100
            
            # 條件：漲幅 >= 5% 且成交量 >= 3000 張
            if percent_change >= 5.0 and volume_lots >= 3000:
                alerts.append(f"<b>{code} {name}</b>\n ↳ 現價：<code>{current_price:.2f}元</code> ❘ 漲幅：<code>+{percent_change:.2f}%</code>\n ↳ 盤中量：<code>{volume_lots:,}張</code>")
                
        if alerts:
            send_telegram("🚨 <b>盤中大戶點火監控</b>\n━━━━━━━━━━━━━━\n" + "\n\n".join(alerts))
        else:
            print("目前無符合條件的股票。")
            
    except Exception as e:
        print(f"掃描錯誤: {e}")

if __name__ == '__main__':
    main()
