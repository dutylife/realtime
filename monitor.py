import os
import requests
import pandas as pd
import yfinance as yf

TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID').split(',')

# 你的終極自選股名單
WATCH_STOCKS = {
    '5655': '健喬', '3338': '泰碩', '6805': '富世達', '3034': '聯詠', '6435': '大中',
    '6230': '尼得科超眾', '3483': '力致', '8261': '富森', '8255': '朋程', '1815': '富陶',
    '5340': '建榮', '8081': '致新', '6719': '力智', '6584': '南俊國際', '4912': '聯德控股-KY',
    '5475': '德宏', '3367': '臺慶科', '3026': '禾伸堂', '2472': '立積電', '6187': '萬潤',
    '6640': '均華', '6173': '信昌電', '3824': '光環', '2467': '志聖', '6223': '旺矽',
    '6706': '恵特', '2360': '致茂', '3093': '港建', '5443': '均豪', '6664': '群翊',
    '6442': '光聖', '6715': '嘉基', '6197': '佳必琪', '2458': '義隆', '2449': '京元電子',
    '1560': '中砂', '3360': '明泰', '6669': '緯穎', '2345': '智邦', '1513': '中興電',
    '6282': '康舒', '2330': '台積電', '6691': '洋基工程', '6139': '亞翔', '6944': '元聯實業',
    '6196': '帆宣', '6667': '信科', '3680': '家登', '8028': '昇陽半導體', '3374': '精材',
    '8299': '群聯', '2337': '旺宏', '8110': '華東', '6510': '精測', '4772': '台特化',
    '5434': '崇越', '6770': '力積電', '2344': '華邦電', '8271': '宇瞻', '6108': '競國',
    '3189': '景碩', '6274': '台燿', '3715': '定穎投控', '2355': '敬鵬', '2383': '台光電',
    '6213': '聯茂', '3044': '健鼎', '6269': '台郡', '3081': '聯亞', '3163': '波若威',
    '6451': '訊芯-KY', '7772': '羅昇', '3205': '台亞科', '2426': '鼎元', '3363': '上詮',
    '3450': '聯鈞', '4991': '聯捷-KY', '5388': '中磊', '5009': '榮剛', '8033': '雷虎',
    '1584': '精剛', '2637': '慧洋-KY', '7402': '邑昇', '5371': '中光電', '6829': '千附精密',
    '3004': '豐達科', '2356': '英業達', '3015': '全漢', '2464': '盟立', '1597': '直得',
    '2049': '上銀', '6166': '凌華', '3260': '威剛', '8374': '羅昇', '2359': '所羅門',
    '2354': '鴻準', '5351': '鈺創', '3532': '台勝科', '6182': '合晶', '6239': '力成',
    '8064': '東捷', '3508': '位速', '6285': '啟碁', '3016': '嘉晶', '3707': '漢磊',
    '2409': '友達', '4542': '科嶠', '3491': '昇達科', '6271': '同欣電', '7709': '榮田',
    '2312': '金寶', '3443': '創意', '2454': '聯發科', '3035': '智原', '3529': '力旺',
    '4916': '事欣科', '3661': '世芯-KY', '6423': '億而得', '6643': 'M31', '6533': '晶心科',
    '6531': '愛普*', '2401': '凌陽', '2317': '鴻海', '2303': '聯電', '6526': '達發',
    '6679': '鈺太', '5236': '凌陽創新', '6462': '神準', '2347': '聯強', '3231': '緯創',
    '3169': '亞信', '6695': '宏致', '2382': '廣達', '2379': '瑞昱', '4962': '凌通',
    '3588': '通嘉', '6415': '矽力*-KY', '2308': '台達電', '3323': '加百裕', '3122': '利說',
    '5299': '杰力', '6781': 'AES-KY', '3211': '順達', '7822': '信利科', '2429': '銘旺科',
    '6530': '創威', '6129': '普誠', '6138': '茂達', '4973': '廣穎', '6141': '柏承',
    '1528': '恩德', '3673': 'TPK-KY', '2002': '中鋼', '7828': '創新新服務', '3563': '牧德',
    '4915': '致伸', '1409': '新纖', '3227': '原相', '2293': '億光', '3014': '聯陽',
    '8039': '台虹', '1101': '台泥', '1714': '和桐', '3550': '聯玖', '2332': '友訊',
    '8155': '博智', '6290': '良維', '3706': '神達', '2377': '微星', '3324': '雙鴻',
    '3017': '奇鋐', '2353': '宏碁', '2395': '研華', '3417': '癸生', '3048': '益登',
    '2465': '麗臺', '2301': '光寶科', '5484': '慧友', '2376': '鹿磊', '3533': '嘉澤',
    '3037': '欣興', '2615': '萬海'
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
            pass

def main():
    print("🚀 啟動雙核掃描 (突破點火 + 洗盤V轉)...")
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
            
            # --- 取得盤中各種價格 ---
            current_price = float(df['Close'].iloc[-1])
            open_price = float(df['Open'].iloc[0])
            intraday_low = float(df['Low'].min()) # 抓出盤中最低點
            volume_lots = int(df['Volume'].sum() / 1000)
            
            if open_price == 0 or intraday_low == 0: 
                continue
            
            # 漲跌幅與金額計算
            percent_change = ((current_price - open_price) / open_price) * 100
            turnover_billion = (current_price * volume_lots * 1000) / 100000000
            
            # 計算是否具有「破底翻」特徵
            drop_from_open = ((intraday_low - open_price) / open_price) * 100 # 最深跌幅
            rebound_from_low = ((current_price - intraday_low) / intraday_low) * 100 # 從最低點反彈幅度
            
            # ==========================================
            # 策略一：強勢突破 (漲幅 >= 4% 且 金額 >= 2億)
            # ==========================================
            strategy_1_now = (percent_change >= 4.0 and turnover_billion >= 2.0)
            
            # ==========================================
            # 策略二：洗盤V轉 (早盤跌破2%，隨後反彈超過2.5%，且金額>=1.5億)
            # ==========================================
            strategy_2_now = (drop_from_open <= -2.0 and rebound_from_low >= 2.5 and turnover_billion >= 1.5)
            
            # 只要觸發任一策略，就進入防洗頻判斷
            if strategy_1_now or strategy_2_now:
                past_triggered = False
                
                # --- 時光機防洗頻 (回頭看5分鐘前是否已經發動) ---
                if len(df) > 5:
                    past_df = df.iloc[:-5]
                    past_price = float(past_df['Close'].iloc[-1])
                    past_vol_lots = int(past_df['Volume'].sum() / 1000)
                    past_low = float(past_df['Low'].min())
                    
                    past_pct = ((past_price - open_price) / open_price) * 100
                    past_turnover = (past_price * past_vol_lots * 1000) / 100000000
                    past_drop = ((past_low - open_price) / open_price) * 100
                    past_rebound = ((past_price - past_low) / past_low) * 100
                    
                    past_strat_1 = (past_pct >= 4.0 and past_turnover >= 2.0)
                    past_strat_2 = (past_drop <= -2.0 and past_rebound >= 2.5 and past_turnover >= 1.5)
                    
                    if past_strat_1 or past_strat_2:
                        past_triggered = True

                # 如果5分鐘前沒觸發，現在觸發了，就發送警報！
                if not past_triggered:
                    # 判斷是哪一種策略觸發的，給予不同的標籤
                    signal_type = "🔥強勢突破" if strategy_1_now else "🪝V轉抄底"
                    
                    alerts.append(
                        f"<b>{code} {name}</b> {signal_type}\n"
                        f" ↳ 現價：<code>{current_price:.2f}元</code> ❘ 漲幅：<code>{percent_change:+.2f}%</code>\n"
                        f" ↳ 盤中量：<code>{volume_lots:,}張</code> ❘ 金額：<code>{turnover_billion:.1f}億</code>"
                    )
                
        if alerts:
            send_telegram("🚨 <b>盤中大戶監控 (新發動)</b>\n━━━━━━━━━━━━━━\n" + "\n\n".join(alerts))
        else:
            print("目前無新發動或V轉的股票。")
            
    except Exception as e:
        print(f"掃描錯誤: {e}")

if __name__ == '__main__':
    main()
