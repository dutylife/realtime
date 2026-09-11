import os
import csv
import requests
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")  # 隱藏 yfinance 的煩人警告

TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID').split(',')

# ============ 參數設定 ============
TOTAL_SESSION_MINUTES = 270          # 台股一天交易時間 9:00-13:30 = 270 分鐘
BASE_TURNOVER_FULLDAY = 2.0          # 策略一：全天基準金額門檻(億)
BASE_TURNOVER_FULLDAY_S2 = 1.5       # 策略二：全天基準金額門檻(億)
MIN_TURNOVER_FLOOR = 0.15            # 開盤極早期的最低門檻，避免噪音
QUIET_PCT_LOW = -1.5                 # 策略三：價格變動區間(避免跟策略一重疊)
QUIET_PCT_HIGH = 2.5
AVG_VOLUME_LOOKBACK_DAYS = "20d"
CACHE_PATH = "avg_volume_cache.csv"
ALERT_STATE_PATH = "alert_state.csv"     # 跨執行的「已發送」紀錄：同一檔股票今天發過一次就不再發

# ---- 策略三分級表：用「近20日平均每日成交金額(億)」當流動性/籌碼活躍度的替代指標 ----
# 小型冷門股(平均每日成交金額 < 0.5億)：太容易因為隨便幾張成交就出現爆表倍數，直接排除策略三
# 每一列: (該級距最低平均日成交金額門檻, 相對量能倍數門檻, 現在金額最低門檻(億), 現在最低張數)
VOLUME_TIERS = [
    (5.0, 1.8, 0.5, 50),   # 大型活躍股：門檻最寬鬆
    (0.5, 2.5, 0.3, 80),   # 中型股：中等門檻
    # 平均日成交金額 < 0.5億 的小型冷門股 -> 不適用策略三，見 compute_metrics
]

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
    '4746': '台耀', '4743': '合一', '4763': '材料-KY', '4766': '南寶', '4772': '台特化',
    '4904': '遠傳', '4908': '前鼎', '4912': '聯德控股-KY', '4915': '致伸', '4916': '事欣科',
    '4919': '新唐', '4931': '新盛力', '4938': '和碩', '4939': '亞電', '4949': '有成精密',
    '4952': '凌通', '4958': '臻鼎-KY', '4966': '譜瑞-KY', '4967': '十銓', '4971': 'IET-KY',
    '4973': '廣穎', '4977': '眾達-KY', '4979': '華星光', '4989': '榮科', '4991': '環宇-KY',
    '5009': '榮剛', '5203': '訊連', '5222': '全訊', '5236': '凌陽創新', '5269': '祥碩',
    '5274': '信驊', '5289': '宜鼎', '5299': '杰力', '5309': '系統電', '5314': '世紀*',
    '5340': '建榮', '5347': '世界', '5351': '鈺創', '5371': '中光電', '5388': '中磊',
    '5425': '台半', '5434': '崇越', '5443': '均豪', '5471': '松翰', '5474': '聰泰',
    '5475': '德宏', '5483': '中美晶', '5484': '慧友', '5519': '隆大', '5521': '工信',
    '5522': '遠雄', '5536': '聖暉*', '5607': '遠雄港', '5608': '四維航', '5871': '中租-KY',
    '5876': '上海商銀', '5904': '寶雅', '6005': '群益證', '6015': '宏遠證', '6023': '元大期',
    '6108': '競國', '6121': '新普', '6125': '廣運', '6129': '普誠', '6138': '茂達',
    '6139': '亞翔', '6141': '柏承', '6166': '凌華', '6173': '信昌電', '6182': '合晶',
    '6187': '萬潤', '6196': '帆宣', '6197': '佳必琪', '6202': '盛群', '6207': '雷科',
    '6213': '聯茂', '6217': '中探針', '6223': '旺矽', '6230': '尼得科超眾', '6233': '旺玖',
    '6239': '力成', '6245': '立端', '6257': '矽格', '6269': '台郡', '6271': '同欣電',
    '6274': '台燿', '6275': '元山', '6282': '康舒', '6285': '啟碁', '6290': '良維',
    '6415': '矽力-KY', '6423': '億而得', '6435': '大中', '6438': '迅得', '6442': '光聖',
    '6451': '訊芯-KY', '6462': '神盾', '6488': '環球晶', '6510': '精測', '6515': '穎崴',
    '6526': '達發', '6530': '創威', '6531': '愛普*', '6533': '晶心科', '6548': '長科*',
    '6558': '興能高', '6560': '欣普羅', '6579': '研揚', '6584': '南俊國際', '6640': '均華',
    '6643': 'M31', '6664': '群翊', '6667': '信紘科', '6669': '緯穎', '6679': '鈺太',
    '6691': '洋基工程', '6695': '芯鼎', '6706': '惠特', '6715': '嘉基', '6719': '力智',
    '6739': '竹陞科技', '6742': '澤米', '6753': '龍德造船', '6770': '力積電', '6781': 'AES-KY',
    '6805': '富世達', '6806': '森崴能源', '6829': '千附精密', '6862': '三集瑞-KY', '6922': '宸曜',
    '6944': '兆聯實業', '6983': '華洋精機', '7402': '邑錡', '7709': '榮田', '7717': '萊德光電-KY',
    '7734': '印能科技', '7750': '新代', '7769': '鴻勁', '7772': '耀穎', '7786': '東方風能',
    '7788': '松川精密', '7795': '長廣', '7822': '倍利科', '7828': '創新服務', '7856': '漢測',
    '7861': '貝爾威勒', '8027': '鈦昇', '8028': '昇陽半導體', '8033': '雷虎', '8039': '台虹',
    '8040': '九暘', '8046': '南電', '8054': '安國', '8058': '耐特', '8064': '東捷',
    '8069': '元太', '8081': '致新', '8103': '瀚荃', '8119': '公信', '8155': '博智',
    '8210': '勤誠', '8222': '寶一', '8227': '巨有科技', '8234': '新漢', '8255': '朋程',
    '8261': '富鼎', '8271': '宇瞻', '8291': '尚茂', '8299': '群聯', '8358': '金居',
    '8374': '羅昇', '8996': '高力', '9103': '美德醫療-DR', '9904': '寶成', '9907': '統一實',
    '9910': '豐泰', '9914': '美利達', '9917': '中保科', '9921': '巨大', '9938': '百和',
    '9958': '世紀鋼'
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
        except Exception:
            pass


def load_alert_state(path):
    """讀取跨執行的發送紀錄：今天已經發過訊號的股票代號集合。隔天自動失效。"""
    today = datetime.now().strftime("%Y-%m-%d")
    state = set()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) != 2:
                        continue
                    date_str, code = row
                    if date_str == today:
                        state.add(code)
        except Exception:
            pass
    return state


def save_alert_state(path, state):
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for code in state:
                writer.writerow([today, code])
    except Exception:
        pass


def load_avg_volume_cache(path):
    """讀取當日快取，若不是今天的就視為過期。每筆存: 日均量(股), 日均成交金額(億)"""
    today = datetime.now().strftime("%Y-%m-%d")
    cache = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) != 4:
                        continue
                    date_str, code, avg_vol, avg_turnover = row
                    if date_str == today:
                        cache[code] = (float(avg_vol), float(avg_turnover))
        except Exception:
            pass
    return cache


def save_avg_volume_cache(path, cache):
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for code, (avg_vol, avg_turnover) in cache.items():
                writer.writerow([today, code, avg_vol, avg_turnover])
    except Exception:
        pass


def fetch_avg_volumes(ticker_suffix_map, cache_path):
    """
    取得每檔股票近20日「日均成交量(股)」與「日均成交金額(億)」。
    後者用來當作股本/市值大小的替代指標，避免冷門小型股用相對量能亂觸發。
    有當日快取就不重打 API，避免每次掃描都重抓 500 檔的日線。
    """
    cache = load_avg_volume_cache(cache_path)
    missing = {code: suf for code, suf in ticker_suffix_map.items() if code not in cache}

    if missing:
        tickers = [f"{code}{suf}" for code, suf in missing.items()]
        try:
            hist = yf.download(tickers, period=AVG_VOLUME_LOOKBACK_DAYS, interval="1d",
                                group_by='ticker', progress=False)
        except Exception:
            hist = None

        for code, suf in missing.items():
            ticker = f"{code}{suf}"
            try:
                if len(tickers) == 1:
                    vol_series = hist['Volume']
                    close_series = hist['Close']
                else:
                    vol_series = hist[ticker]['Volume']
                    close_series = hist[ticker]['Close']
                daily = pd.DataFrame({'vol': vol_series, 'close': close_series}).dropna()
                daily = daily[daily['vol'] > 0]
                if len(daily) > 0:
                    avg_vol = float(daily['vol'].mean())
                    avg_turnover_billion = float((daily['vol'] * daily['close']).mean()) / 100000000
                    cache[code] = (avg_vol, avg_turnover_billion)
            except Exception:
                continue

        save_avg_volume_cache(cache_path, cache)

    return cache


def get_volume_tier(avg_turnover_billion):
    """
    依「近20日平均每日成交金額(億)」判斷分級，回傳 (相對量能倍數門檻, 現在金額最低門檻, 現在最低張數)。
    None 代表這檔股票太冷門，不適用策略三(相對量能再高都是噪音，直接排除)。
    """
    for min_avg_turnover, relative_trigger, min_turnover_now, min_lots in VOLUME_TIERS:
        if avg_turnover_billion >= min_avg_turnover:
            return (relative_trigger, min_turnover_now, min_lots)
    return None


def compute_metrics(df, open_price, avg_daily_volume, avg_turnover_billion):
    """算出單一時間點(某個切片長度)的所有指標，past/now共用同一套邏輯"""
    current_price = float(df['Close'].iloc[-1])
    intraday_low = float(df['Low'].min())
    volume_lots = int(df['Volume'].sum() / 1000)
    elapsed_minutes = max(len(df), 1)

    percent_change = ((current_price - open_price) / open_price) * 100
    turnover_billion = (current_price * volume_lots * 1000) / 100000000
    drop_from_open = ((intraday_low - open_price) / open_price) * 100
    rebound_from_low = ((current_price - intraday_low) / intraday_low) * 100 if intraday_low > 0 else 0

    # 時間校正後的金額門檻：早盤門檻自動放低，但設一個下限避免噪音
    time_ratio = min(elapsed_minutes / TOTAL_SESSION_MINUTES, 1.0)
    dyn_threshold_1 = max(BASE_TURNOVER_FULLDAY * time_ratio, MIN_TURNOVER_FLOOR)
    dyn_threshold_2 = max(BASE_TURNOVER_FULLDAY_S2 * time_ratio, MIN_TURNOVER_FLOOR)

    strategy_1 = (percent_change >= 4.0 and turnover_billion >= dyn_threshold_1)
    strategy_2 = (drop_from_open <= -2.0 and rebound_from_low >= 2.5 and turnover_billion >= dyn_threshold_2)

    # 策略三：相對量能吸籌 —— 依股票大小分級套用不同門檻，小型冷門股直接排除
    strategy_3 = False
    relative_volume = 0.0
    if avg_daily_volume and avg_daily_volume > 0 and avg_turnover_billion is not None:
        tier = get_volume_tier(avg_turnover_billion)
        if tier is not None:
            relative_trigger, min_turnover_now, min_lots = tier
            expected_volume_now = avg_daily_volume * time_ratio
            actual_volume_shares = volume_lots * 1000
            relative_volume = actual_volume_shares / expected_volume_now if expected_volume_now > 0 else 0
            strategy_3 = (relative_volume >= relative_trigger and
                          QUIET_PCT_LOW <= percent_change <= QUIET_PCT_HIGH and
                          turnover_billion >= min_turnover_now and
                          volume_lots >= min_lots)

    return {
        'current_price': current_price,
        'percent_change': percent_change,
        'turnover_billion': turnover_billion,
        'volume_lots': volume_lots,
        'relative_volume': relative_volume,
        'strategy_1': strategy_1,
        'strategy_2': strategy_2,
        'strategy_3': strategy_3,
    }


def main():
    print("🚀 啟動雙核掃描 (自動辨識上市/上櫃通道，含時間校正 + 相對量能)...")

    # --- 階段一：預設抓取上市 (.TW) ---
    tickers_tw = [f"{code}.TW" for code in WATCH_STOCKS.keys()]
    data_tw = yf.download(tickers_tw, period="1d", interval="1m", group_by='ticker', progress=False)

    valid_data = {}
    ticker_suffix_map = {}
    missing_codes = []

    for code in WATCH_STOCKS.keys():
        ticker_tw = f"{code}.TW"
        if ticker_tw in data_tw and not data_tw[ticker_tw].empty:
            valid_data[code] = data_tw[ticker_tw].dropna()
            ticker_suffix_map[code] = ".TW"
        else:
            missing_codes.append(code)

    # --- 階段二：找不到的改抓上櫃 (.TWO) ---
    if missing_codes:
        tickers_two = [f"{code}.TWO" for code in missing_codes]
        data_two = yf.download(tickers_two, period="1d", interval="1m", group_by='ticker', progress=False)

        for code in missing_codes:
            ticker_two = f"{code}.TWO"
            if ticker_two in data_two and not data_two[ticker_two].empty:
                valid_data[code] = data_two[ticker_two].dropna()
                ticker_suffix_map[code] = ".TWO"

    # --- 階段三：取得日均量與日均金額基準(有快取就不重抓) ---
    baseline_dict = fetch_avg_volumes(ticker_suffix_map, CACHE_PATH)

    alert_state = load_alert_state(ALERT_STATE_PATH)
    alerts = []

    for code, df in valid_data.items():
        name = WATCH_STOCKS[code]
        if df.empty:
            continue

        if code in alert_state:
            continue  # 今天已經發過這檔股票的訊號了，不管條件是否再次滿足都不再發

        open_price = float(df['Open'].iloc[0])
        if open_price == 0:
            continue

        baseline = baseline_dict.get(code)
        avg_daily_volume, avg_turnover_billion = baseline if baseline else (None, None)
        now_metrics = compute_metrics(df, open_price, avg_daily_volume, avg_turnover_billion)

        if now_metrics['strategy_1'] or now_metrics['strategy_2'] or now_metrics['strategy_3']:
            if now_metrics['strategy_1']:
                signal_type = "🔥強勢突破"
            elif now_metrics['strategy_2']:
                signal_type = "🪝V轉抄底"
            else:
                signal_type = "🕵️隱性吸籌"

            extra_line = ""
            if now_metrics['strategy_3']:
                extra_line = f"\n ↳ 量能倍數：<code>{now_metrics['relative_volume']:.1f}x</code>（相對該時段應有量）"

            alerts.append(
                f"<b>{code} {name}</b> {signal_type}\n"
                f" ↳ 現價：<code>{now_metrics['current_price']:.2f}元</code> ❘ 漲幅：<code>{now_metrics['percent_change']:+.2f}%</code>\n"
                f" ↳ 盤中量：<code>{now_metrics['volume_lots']:,}張</code> ❘ 金額：<code>{now_metrics['turnover_billion']:.1f}億</code>"
                f"{extra_line}"
            )
            alert_state.add(code)

    save_alert_state(ALERT_STATE_PATH, alert_state)

    if alerts:
        send_telegram("🚨 <b>盤中大戶監控 (新發動)</b>\n━━━━━━━━━━━━━━\n" + "\n\n".join(alerts))
    else:
        print("目前無新發動、V轉或隱性吸籌的股票。")


if __name__ == '__main__':
    main()
