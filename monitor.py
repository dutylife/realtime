import os
import requests
import pandas as pd
import yfinance as yf

TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID').split(',')

WATCH_STOCKS = {
    '2330': '台積電', 
    '2344': '華邦電', 
    '2409': '友達', 
    '2615': '萬海', 
    '3231': '緯創'
}

def send_telegram(message):
    url = f'https://api.telegram.org/bot{TOKEN}/sendMessage'
    for chat_id in CHAT_IDS:
        chat_id = chat_id.strip()
        if not chat_id: 
            continue
        payload = {'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'}
        try:
            requests.post(url, data=payload, timeout=10)
        except Exception as e:
            print(f"❌ 發送給 {chat_id} 失敗: {e}")

def main():
    print("🚀 啟動盤中單次掃描 (極低門檻測試版)...")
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
            
            if open_price == 0: 
                continue
            percent_change = ((current_price - open_price) / open_price) * 100
            
            # --------------------------------------------------------
            # 測試階段：把門檻降到最低，只要有開盤交易就一定會觸發！
            # --------------------------------------------------------
            
            # 條件：漲幅 >= -10% 且 成交量 >= 0 張
            if percent_change >= -10.0 and volume_lots >= 0:
                turnover_billion = (current_price * volume_lots * 1000) / 100000000
                
                alerts.append(
                    f"<b>{code} {name}</b> (測試)\n"
                    f" ↳ 現價：<code>{current_price:.2f}元</code> ❘ 漲幅：<code>{percent_change:+.2f}%</code>\n"
                    f" ↳ 盤中量：<code>{volume_lots:,}張</code> ❘ 金額：<code>{turnover_billion:.1f}億</code>"
                )
                
        if alerts:
            send_telegram("🚨 <b>盤中監控 (測試發送)</b>\n━━━━━━━━━━━━━━\n" + "\n\n".join(alerts))
        else:
            print("目前無符合條件的股票。")
            
    except Exception as e:
        print(f"掃描錯誤: {e}")

if __name__ == '__main__':
    main()
