import os
import requests
import pandas as pd
import yfinance as yf
import warnings
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
warnings.filterwarnings("ignore")

# 隱藏 yfinance 煩人的提示訊息
import logging
logging.getLogger('yfinance').setLevel(logging.CRITICAL)

TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID', '').split(',')

# 台股市值前500監控池
WATCH_STOCKS = {
    '1101': '台泥', '1102': '亞泥', '1103': '嘉泥', '1104': '環泥', '1108': '幸福',
    '1109': '信大', '1110': '東泥', '1201': '味全', '1203': '味王', '1210': '大成',
    '1215': '卜蜂', '1216': '統一', '1217': '愛之味', '1218': '泰山', '1219': '福壽',
    '1220': '台榮', '1225': '福懋油', '1227': '佳格', '1229': '聯華', '1231': '聯華食',
    '1232': '大統益', '1234': '黑松', '1235': '興泰', '1236': '宏亞', '1301': '台塑',
    '1303': '南亞', '1304': '台聚', '1305': '華夏', '1307': '三芳', '1308': '亞聚',
    '1309': '台達化', '1310': '台苯', '1312': '國喬', '1313': '聯成', '1314': '中石化',
    '1315': '達新', '1316': '上曜', '1319': '東陽', '1321': '大洋', '1323': '永裕',
    '1324': '地球', '1325': '恆大', '1326': '台化', '1337': '再生-KY', '1338': '廣華',
    '1339': '昭輝', '1340': '勝悅-KY', '1402': '遠東新', '1409': '新纖', '1413': '宏洲',
    '1414': '東和', '1417': '嘉裕', '1434': '福懋', '1436': '華友聯', '1437': '勤益控',
    '1438': '三地開發', '1440': '南紡', '1441': '大東', '1442': '名軒', '1443': '立益',
    '1444': '力麗', '1445': '大宇', '1447': '力鵬', '1449': '佳和', '1451': '年興',
    '1452': '宏益', '1455': '集盛', '1456': '怡華', '1457': '宜進', '1460': '宏遠',
    '1463': '強盛', '1464': '得力', '1465': '偉全', '1466': '聚隆', '1467': '南緯',
    '1468': '昶和', '1472': '三洋實業', '1473': '台南', '1474': '弘裕', '1475': '業旺',
    '1476': '儒鴻', '1477': '聚陽', '1503': '士電', '1504': '東元', '1506': '正道',
    '1507': '永大', '1513': '中興電', '1514': '亞力', '1515': '力山', '1517': '利奇',
    '1519': '華城', '1521': '大億', '1522': '堤維西', '1524': '耿鼎', '1525': '江申',
    '1526': '日馳', '1527': '鑽全', '1528': '恩德', '1530': '亞崴', '1531': '高林股',
    '1532': '勤美', '1533': '車王電', '1535': '中宇', '1536': '和大', '1537': '廣隆',
    '1538': '正峰', '1540': '喬福', '1541': '錩泰', '1558': '伸興', '1560': '中砂',
    '1568': '倉佑', '1582': '信錦', '1584': '精剛', '1590': '亞德客-KY', '1597': '直得',
    '1603': '華電', '1605': '華新', '1608': '華榮', '1609': '大亞', '1611': '中電',
    '1612': '宏泰', '1614': '三洋電', '1615': '大山', '1616': '億泰', '1617': '榮星',
    '1618': '合機', '1702': '南僑', '1707': '葡萄王', '1708': '東鹼', '1710': '東聯',
    '1711': '永光', '1712': '興農', '1714': '和桐', '1717': '長興', '1718': '中纖',
    '1720': '生達', '1721': '三晃', '1722': '台肥', '1723': '中碳', '1725': '元禎',
    '1727': '中華化', '1730': '花仙子', '1731': '美吾華', '1732': '毛寶', '1734': '杏輝',
    '1735': '日勝化', '1736': '喬山', '1752': '南光', '1760': '寶齡富錦', '1773': '勝一',
    '1783': '和康生', '1785': '光洋科', '1786': '科妍', '1789': '神隆', '1795': '美時',
    '1802': '台玻', '1805': '寶徠', '1808': '潤隆', '1810': '和成', '1815': '富喬',
    '1904': '正隆', '1905': '華紙', '1907': '永豐餘', '1909': '榮成', '2002': '中鋼',
    '2006': '東和鋼鐵', '2007': '燁興', '2009': '第一銅', '2014': '中鴻', '2015': '豐興',
    '2017': '官田鋼', '2020': '美亞', '2023': '燁輝', '2027': '大成鋼', '2028': '威致',
    '2031': '新光鋼', '2033': '佳大', '2034': '允強', '2038': '海光', '2049': '上銀',
    '2059': '川湖', '2062': '橋椿', '2101': '南港', '2103': '台橡', '2105': '正新',
    '2106': '建大', '2107': '厚生', '2201': '裕隆', '2204': '中華', '2206': '三陽工業',
    '2207': '和泰車', '2208': '台船', '2227': '裕日車', '2231': '為升', '2233': '宇隆',
    '2236': '百達-KY', '2239': '英利-KY', '2241': '艾姆勒', '2243': '宏旭-KY', '2247': '汎德永業',
    '2250': 'IKKA-KY', '2301': '光寶科', '2302': '麗正', '2303': '聯電', '2305': '全友',
    '2308': '台達電', '2312': '金寶', '2313': '華通', '2316': '楠梓電', '2317': '鴻海',
    '2323': '中環', '2324': '仁寶', '2327': '國巨', '2328': '廣宇', '2329': '華泰',
    '2330': '台積電', '2331': '精英', '2332': '友訊', '2337': '旺宏', '2338': '光罩',
    '2340': '台亞', '2342': '茂矽', '2344': '華邦電', '2345': '智邦', '2347': '聯強',
    '2348': '海悅', '2349': '錸德', '2351': '順天', '2352': '佳世達', '2353': '宏碁',
    '2354': '鴻準', '2355': '敬鵬', '2356': '英業達', '2357': '華碩', '2359': '所羅門',
    '2360': '致茂', '2362': '藍天', '2363': '矽統', '2365': '昆盈', '2367': '燿華',
    '2368': '金像電', '2376': '技嘉', '2377': '微星', '2379': '瑞昱', '2380': '虹光',
    '2382': '廣達', '2383': '台光電', '2385': '群光', '2388': '威盛', '2392': '正崴',
    '2393': '億光', '2395': '研華', '2401': '凌陽', '2402': '毅嘉', '2404': '漢唐',
    '2405': '浩鑫', '2406': '國碩', '2408': '南亞科', '2409': '友達', '2412': '中華電',
    '2413': '環科', '2414': '精技', '2417': '圓剛', '2420': '新巨', '2421': '建準',
    '2423': '固緯', '2426': '鼎元', '2427': '三商電', '2428': '興勤', '2429': '銘旺科',
    '2433': '互盛電', '2436': '偉詮電', '2439': '美律', '2442': '新美齊', '2449': '京元電子',
    '2450': '神腦', '2451': '創見', '2453': '凌群', '2454': '聯發科', '2455': '全新',
    '2457': '飛宏', '2458': '義隆', '2464': '盟立', '2465': '麗臺', '2467': '志聖',
    '2471': '資通', '2472': '立隆電', '2474': '可成', '2476': '鉅祥', '2477': '美隆電',
    '2478': '大毅', '2481': '強茂', '2482': '連宇', '2485': '兆赫', '2486': '一詮',
    '2488': '漢平', '2489': '瑞軒', '2492': '華新科', '2495': '普安', '2498': '宏達電',
    '2501': '國建', '2504': '國產', '2505': '國揚', '2506': '太設', '2511': '太子',
    '2515': '中工', '2516': '新建', '2520': '冠德', '2524': '京城', '2528': '皇普',
    '2534': '宏盛', '2535': '達欣工', '2536': '宏普', '2537': '聯上發', '2542': '興富發',
    '2545': '皇翔', '2547': '日勝生', '2548': '華固', '2597': '潤弘', '2601': '益航',
    '2603': '長榮', '2605': '新興', '2606': '裕民', '2607': '榮運', '2608': '嘉里大榮',
    '2609': '陽明', '2610': '華航', '2611': '志信', '2612': '中航', '2615': '萬海',
    '2618': '長榮航', '2630': '亞航', '2633': '台灣高鐵', '2634': '漢翔', '2636': '台驊控股',
    '2637': '慧洋-KY', '2642': '宅配通', '2645': '長榮航太', '2702': '華園', '2704': '國賓',
    '2705': '六福', '2707': '晶華', '2723': '美食-KY', '2727': '王品', '2731': '雄獅',
    '2739': '寒舍', '2748': '雲品', '2801': '彰銀', '2809': '京城銀', '2812': '台中銀',
    '2820': '華票', '2823': '中壽', '2834': '臺企銀', '2838': '聯邦銀', '2845': '遠東銀',
    '2849': '安泰銀', '2850': '新產', '2851': '中再保', '2852': '第一保', '2855': '統一證',
    '2867': '三商壽', '2880': '華南金', '2881': '富邦金', '2882': '國泰金', '2883': '開發金',
    '2884': '玉山金', '2885': '元大金', '2886': '兆豐金', '2887': '台新新光金', '2888': '新光金',
    '2889': '國票金', '2890': '永豐金', '2891': '中信金', '2892': '第一金', '2897': '王道銀行',
    '2903': '遠百', '2905': '三商', '2906': '高林', '2908': '特力', '2912': '統一超',
    '2913': '農林', '2915': '潤泰全', '2923': '鼎固-KY', '3002': '歐格', '3003': '健和興',
    '3004': '豐達科', '3005': '神基', '3006': '晶豪科', '3008': '大立光', '3010': '華立',
    '3013': '晟銘電', '3014': '聯陽', '3015': '全漢', '3016': '嘉晶', '3017': '奇鋐',
    '3018': '隆銘綠能', '3019': '亞光', '3022': '威強電', '3023': '信邦', '3024': '憶聲',
    '3025': '星通', '3026': '禾伸堂', '3027': '盛達', '3028': '增你強', '3030': '德律',
    '3032': '偉訓', '3034': '聯詠', '3035': '智原', '3036': '文曄', '3037': '欣興',
    '3038': '全台', '3042': '晶技', '3044': '健鼎', '3045': '台灣大', '3048': '益登',
    '3049': '精金', '3055': '蔚華科', '3056': '總太', '3058': '立德', '3060': '銘異',
    '3062': '建漢', '3090': '日電貿', '3092': '鴻碩', '3105': '穩懋', '3131': '弘塑',
    '3163': '波若威', '3169': '亞信', '3189': '景碩', '3211': '順達', '3227': '原相',
    '3228': '金麗科', '3231': '緯創', '3234': '光環', '3260': '威剛', '3264': '欣銓',
    '3265': '台星科', '3272': '東碩', '3289': '宜特', '3311': '閎暉', '3312': '弘憶股',
    '3317': '尼克森', '3321': '同泰', '3324': '雙鴻', '3338': '泰碩', '3357': '臺慶科',
    '3362': '先進光', '3363': '上詮', '3374': '精材', '3380': '明泰', '3406': '玉晶光',
    '3443': '創意', '3450': '聯鈞', '3481': '群創', '3483': '力致', '3491': '昇達科',
    '3504': '揚明光', '3508': '位速', '3515': '華擎', '3529': '力旺', '3532': '台勝科',
    '3533': '嘉澤', '3535': '晶彩科', '3537': '堡達', '3550': '聯穎', '3563': '牧德',
    '3576': '聯合再生', '3583': '辛耘', '3588': '通嘉', '3596': '智易', '3605': '宏致',
    '3615': '安可', '3624': '光頡', '3625': '西勝', '3661': '世芯-KY', '3665': '貿聯-KY',
    '3673': 'TPK-KY', '3680': '家登', '3702': '大聯大', '3706': '神達', '3707': '漢磊',
    '3711': '日月光投控', '3715': '定穎投控', '4105': '東洋', '4108': '懷特', '4128': '中天',
    '4132': '國鼎', '4142': '國光生', '4147': '中裕', '4164': '承業醫', '4190': '佐登-KY',
    '4540': '全球傳動', '4746': '台耀', '4743': '合一', '4763': '材料-KY', '4766': '南寶', 
    '4772': '台特化', '4904': '遠傳', '4908': '前鼎', '4912': '聯德控股-KY', '4915': '致伸', 
    '4916': '事欣科', '4919': '新唐', '4931': '新盛力', '4938': '和碩', '4939': '亞電', 
    '4949': '有成精密', '4952': '凌通', '4958': '臻鼎-KY', '4966': '譜瑞-KY', '4967': '十銓', 
    '4971': 'IET-KY', '4973': '廣穎', '4977': '眾達-KY', '4979': '華星光', '4989': '榮科', 
    '4991': '環宇-KY', '5009': '榮剛', '5203': '訊連', '5222': '全訊', '5236': '凌陽創新', 
    '5269': '祥碩', '5274': '信驊', '5289': '宜鼎', '5299': '杰力', '5309': '系統電', 
    '5314': '世紀*', '5340': '建榮', '5347': '世界', '5351': '鈺創', '5371': '中光電', 
    '5388': '中磊', '5425': '台半', '5434': '崇越', '5443': '均豪', '5471': '松翰', 
    '5474': '聰泰', '5475': '德宏', '5483': '中美晶', '5484': '慧友', '5519': '隆大', 
    '5521': '工信', '5522': '遠雄', '5536': '聖暉*', '5607': '遠雄港', '5608': '四維航', 
    '5871': '中租-KY', '5876': '上海商銀', '5904': '寶雅', '6005': '群益證', '6015': '宏遠證', 
    '6023': '元大期', '6108': '競國', '6121': '新普', '6125': '廣運', '6129': '普誠', 
    '6138': '茂達', '6139': '亞翔', '6141': '柏承', '6166': '凌華', '6173': '信昌電', 
    '6182': '合晶', '6187': '萬潤', '6196': '帆宣', '6197': '佳必琪', '6202': '盛群', 
    '6207': '雷科', '6213': '聯茂', '6217': '中探針', '6223': '旺矽', '6230': '尼得科超眾', 
    '6233': '旺玖', '6239': '力成', '6245': '立端', '6257': '矽格', '6269': '台郡', 
    '6271': '同欣電', '6274': '台燿', '6275': '元山', '6282': '康舒', '6285': '啟碁', 
    '6290': '良維', '6415': '矽力-KY', '6423': '億而得', '6435': '大中', '6438': '迅得', 
    '6442': '光聖', '6451': '訊芯-KY', '6462': '神盾', '6488': '環球晶', '6510': '精測', 
    '6515': '穎崴', '6526': '達發', '6530': '創威', '6531': '愛普*', '6533': '晶心科', 
    '6548': '長科*', '6558': '興能高', '6560': '欣普羅', '6579': '研揚', '6584': '南俊國際', 
    '6640': '均華', '6643': 'M31', '6664': '群翊', '6667': '信紘科', '6669': '緯穎', 
    '6679': '鈺太', '6691': '洋基工程', '6695': '芯鼎', '6706': '惠特', '6715': '嘉基', 
    '6719': '力智', '6739': '竹陞科技', '6742': '澤米', '6753': '龍德造船', '6770': '力積電', 
    '6781': 'AES-KY', '6805': '富世達', '6806': '森崴能源', '6829': '千附精密', 
    '6862': '三集瑞-KY', '6922': '宸曜', '6944': '兆聯實業', '6983': '華洋精機', '7402': '邑錡', 
    '7709': '榮田', '7717': '萊德光電-KY', '7734': '印能科技', '7750': '新代', '7769': '鴻勁', 
    '7772': '耀穎', '7786': '東方風能', '7788': '松川精密', '7795': '長廣', '7822': '倍利科', 
    '7828': '創新服務', '7856': '漢測', '7861': '貝爾威勒', '8027': '鈦昇', '8028': '昇陽半導體', 
    '8033': '雷虎', '8039': '台虹', '8040': '九暘', '8046': '南電', '8054': '安國', 
    '8058': '耐特', '8064': '東捷', '8069': '元太', '8081': '致新', '8103': '瀚荃', 
    '8119': '公信', '8155': '博智', '8210': '勤誠', '8222': '寶一', '8227': '巨有科技', 
    '8234': '新漢', '8255': '朋程', '8261': '富鼎', '8271': '宇瞻', '8291': '尚茂', 
    '8299': '群聯', '8358': '金居', '8374': '羅昇', '8996': '高力', '9103': '美德醫療-DR', 
    '9904': '寶成', '9907': '統一實', '9910': '豐泰', '9914': '美利達', '9917': '中保科', 
    '9921': '巨大', '9938': '百和', '9958': '世紀鋼'
}

def send_telegram(message):
    url = f'https://api.telegram.org/bot{TOKEN}/sendMessage'
    for chat_id in CHAT_IDS:
        chat_id = chat_id.strip()
        if not chat_id: 
            continue
        payload = {'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML', 'disable_web_page_preview': True}
        try:
            requests.post(url, data=payload, timeout=10)
        except Exception:
            pass

TAIPEI = ZoneInfo("Asia/Taipei")


def is_trading_session():
    """使用證交所官方年度休市表，資料異常時不推播。"""
    now = datetime.now(TAIPEI)
    today = now.date()
    if today.weekday() >= 5:
        print(f"🛑 {today} 週末休市，略過推播。")
        return False
    if not ((now.hour == 9) or (10 <= now.hour <= 12) or
            (now.hour == 13 and now.minute <= 35)):
        print(f"🛑 台灣時間 {now:%H:%M} 不在盤中監控時段，略過推播。")
        return False

    year_roc = today.year - 1911
    url = "https://www.twse.com.tw/rwd/zh/holidaySchedule/holidaySchedule"
    try:
        response = requests.get(url, params={"response": "json", "queryYear": year_roc}, timeout=12)
        response.raise_for_status()
        calendar = response.json()
        rows = calendar.get("data")
        if not isinstance(rows, list) or not rows:
            raise ValueError("證交所休市表為空")
        # 先確認回傳的年度，避免查詢參數被忽略時使用錯誤年度
        title = str(calendar.get("title", ""))
        if str(year_roc) not in title:
            raise ValueError(f"證交所休市表年度不符：{title}")
        for row in rows:
            if len(row) < 2 or str(row[0]) != today.isoformat():
                continue
            event = str(row[1])
            # 「最後交易日」「開始交易日」雖出現在行事曆，仍是交易日
            if "交易日" not in event:
                print(f"🛑 證交所休市：{today} {event}，不掃描、不推播。")
                return False
        print(f"✅ 證交所行事曆確認 {today} 為交易日。")
        return True
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        print(f"⚠️ 無法可靠確認今日是否開市：{exc}；安全停止，不推播。")
        return False


def localize_intraday_index(df):
    """將 Yahoo 分鐘線統一為台灣時區，避免 UTC 日期誤判。"""
    df = df.copy()
    if df.index.tz is None:
        df.index = df.index.tz_localize(TAIPEI)
    else:
        df.index = df.index.tz_convert(TAIPEI)
    return df


def main():
    if not is_trading_session():
        return
    print("🚀 啟動雙核掃描 (新增日K、月線與支撐壓力計算)...")
    
    tickers_tw = [f"{code}.TW" for code in WATCH_STOCKS.keys()]
    
    # 同時抓取 1分鐘線(看盤中) 與 日線(算月線與支撐壓力)
    print("📥 正在下載上市股票資料...")
    data_tw_1m = yf.download(tickers_tw, period="2d", interval="1m", group_by='ticker', progress=False)
    data_tw_1d = yf.download(tickers_tw, period="2mo", interval="1d", group_by='ticker', progress=False)
    
    valid_1m_data = {}
    valid_1d_data = {}
    missing_codes = []
    
    for code in WATCH_STOCKS.keys():
        ticker_tw = f"{code}.TW"
        if ticker_tw in data_tw_1m and not data_tw_1m[ticker_tw].empty:
            valid_1m_data[code] = data_tw_1m[ticker_tw].dropna()
            valid_1d_data[code] = data_tw_1d[ticker_tw].dropna() if ticker_tw in data_tw_1d else pd.DataFrame()
        else:
            missing_codes.append(code)
            
    # 處理上櫃股票 (補缺)
    if missing_codes:
        print(f"📥 正在下載上櫃股票資料 (共 {len(missing_codes)} 檔)...")
        tickers_two = [f"{code}.TWO" for code in missing_codes]
        data_two_1m = yf.download(tickers_two, period="2d", interval="1m", group_by='ticker', progress=False)
        data_two_1d = yf.download(tickers_two, period="2mo", interval="1d", group_by='ticker', progress=False)
        
        for code in missing_codes:
            ticker_two = f"{code}.TWO"
            if ticker_two in data_two_1m and not data_two_1m[ticker_two].empty:
                valid_1m_data[code] = data_two_1m[ticker_two].dropna()
                valid_1d_data[code] = data_two_1d[ticker_two].dropna() if ticker_two in data_two_1d else pd.DataFrame()

    alerts = []
    
    print("⚙️ 開始計算雷達條件與當沖關卡...")
    for code, df in valid_1m_data.items():
        name = WATCH_STOCKS[code]
        if df.empty: 
            continue
            
        df = localize_intraday_index(df)
        today_date = datetime.now(TAIPEI).date()
        # 不使用前一交易日資料冒充今天的盤中訊號
        today_df = df[df.index.date == today_date]
        past_df = df[df.index.date < today_date]
        if today_df.empty:
            continue
        # 盤中資料必須夠新鮮，避免 Yahoo 暫停更新時重發舊訊號
        last_bar_time = today_df.index[-1].to_pydatetime()
        data_age = datetime.now(TAIPEI) - last_bar_time
        if data_age > timedelta(minutes=10) or data_age < timedelta(minutes=-2):
            continue
        
        if today_df.empty: continue
            
        if past_df.empty:
            prev_close = float(today_df['Open'].iloc[0])
        else:
            prev_close = float(past_df['Close'].iloc[-1])
            
        if prev_close == 0: continue

        # --- 盤中 1分鐘線 向量化計算 ---
        cum_vol_lots = today_df['Volume'].cumsum() / 1000
        turnovers = (today_df['Close'] * cum_vol_lots * 1000) / 100000000
        pcts = ((today_df['Close'] - prev_close) / prev_close) * 100
        cum_mins = today_df['Low'].cummin()
        drops = ((cum_mins - prev_close) / prev_close) * 100
        rebounds = ((today_df['Close'] - cum_mins) / cum_mins) * 100

        # 最新報價與盤中動態數據
        current_price = float(today_df['Close'].iloc[-1])
        percent_change = float(pcts.iloc[-1])
        
        day_high = float(today_df['High'].max())
        day_low = float(today_df['Low'].min())
        amplitude = ((day_high - day_low) / prev_close) * 100
        
        # 均價 (VWAP)
        total_vol = today_df['Volume'].sum()
        vwap = float((today_df['Close'] * today_df['Volume']).sum() / total_vol) if total_vol > 0 else current_price
        
        # --- 日線資料計算：支撐、壓力、月線 ---
        df_day = valid_1d_data.get(code, pd.DataFrame())
        ma_20, pressure_1, pressure_2, support_1, support_2 = 0, 0, 0, 0, 0
        
        if len(df_day) >= 2:
            # iloc[-2] 是昨天資料
            yest_high = float(df_day['High'].iloc[-2])
            yest_low = float(df_day['Low'].iloc[-2])
            yest_close = float(df_day['Close'].iloc[-2])
            
            # 月均線 (20MA)
            if len(df_day) >= 20:
                ma_20 = float(df_day['Close'].tail(20).mean())
            else:
                ma_20 = float(df_day['Close'].mean())
            
            # Pivot Points 支撐壓力算法
            pp = (yest_high + yest_low + yest_close) / 3
            pressure_1 = (2 * pp) - yest_low
            pressure_2 = pp + (yest_high - yest_low)
            support_1 = (2 * pp) - yest_high
            support_2 = pp - (yest_high - yest_low)
        
        # --- 動態分級門檻 (金額與 % 數雙重動態調整) ---
        if current_price >= 300:
            target_brk = 0.3; target_v = 0.15
            target_drop = -1.0; target_rebound = 0.8  # 高價股：跌 1.0% 彈 0.8% 即可觸發
            target_up = 1.0                           # 高價股：漲 1.0% 即視為發動
        elif current_price >= 100:
            target_brk = 0.5; target_v = 0.25
            target_drop = -1.2; target_rebound = 1.2
            target_up = 1.2
        elif current_price >= 50:
            target_brk = 0.8; target_v = 0.4
            target_drop = -1.5; target_rebound = 1.5
            target_up = 1.5
        else:
            target_brk = 1.0; target_v = 0.5
            target_drop = -2.0; target_rebound = 2.0  # 低價股：震幅大，需跌 2.0% 彈 2.0% 過濾雜訊
            target_up = 2.0

        # --- 策略觸發遮罩 (改吃動態 % 數參數) ---
        strat1_mask = (pcts >= target_up) & (turnovers >= target_brk)
        strat2_mask = (drops <= target_drop) & (rebounds >= target_rebound) & (turnovers >= target_v)
        
        strategy_1_now = bool(strat1_mask.iloc[-1])
        strategy_2_now = bool(strat2_mask.iloc[-1])
        
        if strategy_1_now or strategy_2_now:
            # 4分鐘記憶過濾法
            cutoff_time = today_df.index[-1] - pd.Timedelta(minutes=4)
            past_strat1_mask = strat1_mask[today_df.index < cutoff_time]
            past_strat2_mask = strat2_mask[today_df.index < cutoff_time]
            
            past_strat_1 = past_strat1_mask.any() if not past_strat1_mask.empty else False
            past_strat_2 = past_strat2_mask.any() if not past_strat2_mask.empty else False
            
            alert_strat1 = strategy_1_now and not past_strat_1
            alert_strat2 = strategy_2_now and not past_strat_2
            
            if alert_strat1 or alert_strat2:
                # 決定戰報的標題
                strategy_title = "氣象預報中 (當沖)..." if alert_strat2 else "主力點火中 (波段)..."
                strategy_sub = "小風小浪見好就收" if percent_change < 3 else "乘風破浪抱緊處理"
                
                # 停損直接綁定最深支撐 (支撐2)
                stop_loss = support_2
                
                # 專屬籌碼K線連結 (正確路徑，附帶 f00025 參數)
                chart_link = f"https://www.cmoney.tw/finance/{code}/f00025"
                
                # 組裝 HTML 專業戰報 (黃燈號 + 純文字標題)
                alert_msg = f"""🟡 <b>{code} {name}</b>
{strategy_title}
{strategy_sub}
浪高: <code>{percent_change:+.2f}%</code>
停損: <code>{stop_loss:.2f}</code>
壓力2: <code>{pressure_2:.2f}</code>
壓力1: <code>{pressure_1:.2f}</code>
支撐1: <code>{support_1:.2f}</code>
收盤: <code>{current_price:.2f}</code>
均價: <code>{vwap:.2f}</code>
月均價: <code>{ma_20:.2f}</code>
振幅: <code>{amplitude:.2f}%</code>

📊 <a href='{chart_link}'>點我看技術線圖</a>"""
                
                alerts.append(alert_msg)
            
    if alerts:
        # 只取前 15 檔，避免 Telegram 字數過長報錯
        top_alerts = alerts[:15]
        send_telegram("🚨 <b>GPT REAL TIME TRACKER</b>\n━━━━━━━━━━━━━━\n" + "\n\n━━━━━━━━━━━━━━\n".join(top_alerts))
        print(f"✅ 成功發送 {len(top_alerts)} 檔股票戰報！")
    else:
        print("😴 目前無起漲或V轉的股票。")

if __name__ == '__main__':
    main()
