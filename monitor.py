import os
import json
import time
import urllib.parse
import requests
import pandas as pd
import warnings
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo
warnings.filterwarnings("ignore")

TOKEN = os.getenv('TELEGRAM_TOKEN')
CHAT_IDS = os.getenv('TELEGRAM_CHAT_ID', '').split(',')
RECORD_FILE = "daily_alerts_record.json"  # 紀錄每檔股票「今天已經發送了第幾波」
LOOP = os.getenv('LOOP') == '1'          # 1 = 一直跑到收盤，每分鐘掃一次（同一支程式，紀錄留在記憶體裡）
DRY_RUN = os.getenv('DRY_RUN') == '1'    # 1 = 只印出來，不發 Telegram（測試用）
TEST_MSG = os.getenv('TEST_MSG') == '1'  # 1 = 只發一則測試訊息，確認 Telegram 設定正常
FIRST_WAVE_ONLY = True                   # True = 每檔一天只通知「首波」一次（12/10 選A）
SCAN_EVERY = 60                          # 幾秒掃一次
LOOP_START = dtime(9, 0, 30)
LOOP_END = dtime(13, 32)

# 即時資料：Yahoo 奇摩股市（延遲 0 秒；原本 yfinance 的台股 1 分 K 晚 20 分鐘）
YTW = 'https://tw.stock.yahoo.com/_td-stock/api/resource/'
UA = {'User-Agent': 'Mozilla/5.0'}
BATCH = 50

# 台股市值前500監控池 (維持你的原清單)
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

TAIPEI = ZoneInfo("Asia/Taipei")

# === 波段紀錄管理 (紀錄今天每檔股票已發送了「幾波」) ===
def load_wave_records():
    today_str = datetime.now(TAIPEI).strftime("%Y-%m-%d")
    if os.path.exists(RECORD_FILE):
        try:
            with open(RECORD_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if today_str in data:
                    return data[today_str]
        except Exception:
            pass
    return {}

def save_wave_records(records):
    today_str = datetime.now(TAIPEI).strftime("%Y-%m-%d")
    data = {today_str: records}
    try:
        with open(RECORD_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def send_telegram(message):
    if DRY_RUN:
        print(message)
        return
    url = f'https://api.telegram.org/bot{TOKEN}/sendMessage'
    for chat_id in CHAT_IDS:
        chat_id = chat_id.strip()
        if not chat_id:
            continue
        payload = {'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML', 'disable_web_page_preview': True}
        try:
            r = requests.post(url, data=payload, timeout=10)
            if r.status_code != 200:
                print(f"⚠️ Telegram 傳送失敗 HTTP {r.status_code}")
        except Exception as exc:
            print(f"⚠️ Telegram 傳送失敗 {type(exc).__name__}")  # 不印網址，避免把金鑰印進紀錄

def is_trading_day(now=None):
    now = now or datetime.now(TAIPEI)
    today = now.date()
    if today.weekday() >= 5:
        print(f"🛑 {today} 週末休市，略過推播。")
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
        title = str(calendar.get("title", ""))
        if str(year_roc) not in title:
            raise ValueError(f"證交所休市表年度不符：{title}")
        for row in rows:
            if len(row) < 2 or str(row[0]) != today.isoformat():
                continue
            event = str(row[1])
            if "交易日" not in event:
                print(f"🛑 證交所休市：{today} {event}，不掃描、不推播。")
                return False
        return True
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        # 12/11：證交所休市表讀不到就整天停掉，雷達一整天都沒跑。
        # 改成「不確定」：照常開始，看今天到底有沒有成交，09:30 還沒有任何成交才當作休市。
        print(f"⚠️ 證交所休市表讀不到（{type(exc).__name__}）：改看今天有沒有成交來判斷。")
        return None

def in_session(now):
    return (now.hour == 9) or (10 <= now.hour <= 12) or (now.hour == 13 and now.minute <= 35)

def is_trading_session():
    now = datetime.now(TAIPEI)
    if not in_session(now):
        print(f"🛑 台灣時間 {now:%H:%M} 不在盤中監控時段，略過推播。")
        return False
    return is_trading_day(now) is not False

# === 即時資料 (Yahoo 奇摩股市) ===
def _get_json(url, tries=2):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=20)
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(1 + i)
    return None

def resolve_symbols(codes):
    """查每檔是上市(.TW)還是上櫃(.TWO)：全部用 .TW 去問，Yahoo 奇摩會回正確的市場。"""
    out = {}
    for i in range(0, len(codes), BATCH):
        part = codes[i:i + BATCH]
        j = _get_json(YTW + 'StockServices.stockList;symbols=' + ','.join(c + '.TW' for c in part))
        for x in j if isinstance(j, list) else []:
            sym = str((x or {}).get('symbol') or '')
            code = sym.split('.')[0]
            if code in part and sym.endswith(('.TW', '.TWO')):
                out[code] = sym
    return out

def _to_df(item):
    ch = (item or {}).get('chart') or {}
    meta = ch.get('meta') or {}
    ts = ch.get('timestamp') or []
    q = ((ch.get('indicators') or {}).get('quote') or [{}])[0]
    cols = {'Open': q.get('open'), 'High': q.get('high'), 'Low': q.get('low'),
            'Close': q.get('close'), 'Volume': q.get('volume')}
    if not ts or any(not isinstance(v, list) or len(v) != len(ts) for v in cols.values()):
        return None, meta
    df = pd.DataFrame(cols, index=pd.to_datetime(ts, unit='s', utc=True).tz_convert(TAIPEI)).astype(float)
    df = df[~df.index.duplicated(keep='last')].dropna()
    df['Volume'] = df['Volume'] * 1000  # Yahoo 奇摩的量是「張」，換成「股」，下面成交金額公式維持原樣
    return df, meta

def fetch_charts(symbols, period=None):
    """一次問 50 檔。若某一檔代號壞掉整批會失敗，就拆半再問，把壞的那檔隔開。"""
    frames, metas = {}, {}

    def ask(part):
        q = urllib.parse.quote(json.dumps(part, separators=(',', ':')))
        url = (YTW + 'FinanceChartService.ApacLibraCharts' + (f';period={period}' if period else '')
               + f';symbols={q};type=tick')
        j = _get_json(url)
        if isinstance(j, list):
            for item in j:
                df, meta = _to_df(item)
                sym = str((item or {}).get('symbol') or meta.get('symbol') or '')
                code = sym.split('.')[0]
                if df is not None and not df.empty and code:
                    frames[code] = df
                    metas[code] = meta
        elif isinstance(j, dict) and len(part) > 1:
            mid = len(part) // 2
            ask(part[:mid])
            ask(part[mid:])

    for i in range(0, len(symbols), BATCH):
        ask(symbols[i:i + BATCH])
    return frames, metas

def get_dynamic_targets(current_price):
    """回傳: (最低成交金額億, 洗盤拉回門檻%, 向上突破門檻%)"""
    if current_price >= 300:
        return 0.15, 1.0, 0.8
    elif current_price >= 100:
        return 0.25, 1.2, 1.2
    elif current_price >= 50:
        return 0.40, 1.5, 1.5
    else:
        return 0.50, 2.0, 2.0

def scan(now, intraday, metas, daily, sent_waves_record):
    """掃一次全部股票，回傳這次要發的訊息。邏輯、門檻、訊息內容都跟原本一樣。"""
    alerts = []
    today_date = now.date()
    for code, df in intraday.items():
        name = WATCH_STOCKS.get(code, '')
        if df.empty: continue

        today_df = df[df.index.date == today_date].copy()
        if today_df.empty: continue

        last_bar_time = today_df.index[-1].to_pydatetime()
        if (now - last_bar_time) < timedelta(minutes=-2):
            continue

        df_day = daily.get(code, pd.DataFrame())
        past_day = df_day[df_day.index.date < today_date] if not df_day.empty else df_day
        prev_close = float((metas.get(code) or {}).get('previousClose') or 0)
        if prev_close <= 0:
            prev_close = float(today_df['Open'].iloc[0]) if past_day.empty else float(past_day['Close'].iloc[-1])
        if prev_close == 0: continue

        # --- 計算累計成交金額 (億) ---
        cum_vol_lots = today_df['Volume'].cumsum() / 1000
        today_df['Turnover'] = (today_df['Close'] * cum_vol_lots * 1000) / 100000000

        current_price = float(today_df['Close'].iloc[-1])
        target_v, target_pullback, target_rebound = get_dynamic_targets(current_price)

        # ==========================================
        # 核心：Zig-Zag 波段狀態機 (判斷洗盤與再次發動)
        # ==========================================
        waves = []
        state = 'down'  # 預設先尋找低點
        last_trough = float(today_df['Low'].iloc[0])
        last_peak = float(today_df['High'].iloc[0])

        for idx, high, low, close, turnover in zip(today_df.index, today_df['High'], today_df['Low'],
                                                   today_df['Close'], today_df['Turnover']):
            high, low, close, turnover = float(high), float(low), float(close), float(turnover)

            if state == 'down':
                # 在下降/洗盤階段，持續更新最低點
                last_trough = min(last_trough, low)
                rebound_pct = (close - last_trough) / prev_close * 100

                # 若從低點反彈超過門檻，且成交量達標，視為「發動一波」
                if rebound_pct >= target_rebound and turnover >= target_v:
                    waves.append({
                        'time': idx,
                        'trough': last_trough,
                        'rebound_pct': rebound_pct,
                        'trigger_price': close
                    })
                    state = 'up'  # 轉為上升狀態，開始找高點
                    last_peak = high
            else:
                # 在上升階段，持續更新最高點
                last_peak = max(last_peak, high)
                pullback_pct = (last_peak - close) / prev_close * 100

                # 若從高點拉回超過門檻，視為「主力洗盤」，重新重置準備抓下一波
                # (如果開局直接鎖漲停，這裡拉回為 0，就不會重置，自然不會狂發通知)
                if pullback_pct >= target_pullback:
                    state = 'down'
                    last_trough = low

        # ==========================================
        # 比對今日發送紀錄，看有沒有產生「新的波段」
        # ==========================================
        current_wave_count = len(waves)
        recorded_wave_count = sent_waves_record.get(code, 0)

        # 如果計算出來的波段數 > 紀錄裡發送過的波段數，代表又有新的一波！
        if current_wave_count > recorded_wave_count:
            latest_wave = waves[-1]
            time_since_trigger = now - latest_wave['time'].to_pydatetime()

            # 每檔一天只通知一次：今天已經算過波段的，後面的第 2、3 波都不發
            first_time = recorded_wave_count == 0

            # 確保這個訊號是最近發生的 (避免中午重啟時，把早上的波段又發一次)
            if time_since_trigger <= timedelta(minutes=15) and (first_time or not FIRST_WAVE_ONLY):

                # --- 計算其他面板數據 (月線、支撐壓力)：用「昨天」的日K ---
                ma_20, pressure_1, pressure_2, support_1, support_2 = 0, 0, 0, 0, 0
                if len(past_day) >= 1:
                    yest_high = float(past_day['High'].iloc[-1])
                    yest_low = float(past_day['Low'].iloc[-1])
                    yest_close = float(past_day['Close'].iloc[-1])
                    closes = list(past_day['Close'].tail(19)) + [current_price]  # 月均價含今天
                    ma_20 = float(sum(closes) / len(closes))
                    pp = (yest_high + yest_low + yest_close) / 3
                    pressure_1, pressure_2 = (2 * pp) - yest_low, pp + (yest_high - yest_low)
                    support_1, support_2 = (2 * pp) - yest_high, pp - (yest_high - yest_low)

                day_high, day_low = float(today_df['High'].max()), float(today_df['Low'].min())
                amplitude = ((day_high - day_low) / prev_close) * 100
                total_vol = today_df['Volume'].sum()
                vwap = float((today_df['Close'] * today_df['Volume']).sum() / total_vol) if total_vol > 0 else current_price
                percent_change = ((current_price - prev_close) / prev_close) * 100

                # 動態標題：第幾波發動
                if current_wave_count > 1:
                    strategy_title = f"🌊 第 {current_wave_count} 波發動 (洗盤後再次轉強)"
                else:
                    strategy_title = "🔥 主力點火中 (首波突破)"

                strategy_sub = "小風小浪見好就收" if percent_change < 3 else "乘風破浪抱緊處理"
                chart_link = f"https://www.cmoney.tw/finance/{code}/f00025"
                trigger_at = latest_wave['time'].strftime('%H:%M')

                alert_msg = f"""🟡 <b>{code} {name}</b>
{strategy_title} <code>{trigger_at}</code>
{strategy_sub}
漲幅: <code>{percent_change:+.2f}%</code>
停損: <code>{support_2:.2f}</code>
壓力2: <code>{pressure_2:.2f}</code>
壓力1: <code>{pressure_1:.2f}</code>
支撐1: <code>{support_1:.2f}</code>
收盤: <code>{current_price:.2f}</code>
均價: <code>{vwap:.2f}</code>
月均價: <code>{ma_20:.2f}</code>
振幅: <code>{amplitude:.2f}%</code>

📊 <a href='{chart_link}'>點我看技術線圖</a>"""
                alerts.append(alert_msg)

            # 不論有沒有發送成功，我們都把「已發生波段數」推進，避免下次一直卡在這
            sent_waves_record[code] = current_wave_count
    return alerts

def send_alerts(alerts, now):
    # 一則最多 10 檔（Telegram 一則訊息有字數上限），超過就分好幾則發，不再丟掉
    for i in range(0, len(alerts), 10):
        part = alerts[i:i + 10]
        send_telegram(f"🚨 <b>Gemini 盤中即時監控雷達</b> {now:%H:%M}\n━━━━━━━━━━━━━━\n"
                      + "\n\n━━━━━━━━━━━━━━\n".join(part))

def load_market():
    codes = list(WATCH_STOCKS.keys())
    symbols = {}
    for _ in range(3):
        symbols = resolve_symbols(codes)
        if len(symbols) >= len(codes) * 0.8:
            break
        time.sleep(5)
    print(f"📋 監控 {len(symbols)} / {len(codes)} 檔（上市 {sum(s.endswith('.TW') for s in symbols.values())}、上櫃 {sum(s.endswith('.TWO') for s in symbols.values())}）")
    daily, _ = fetch_charts(list(symbols.values()), period='d')
    print(f"📥 日K {len(daily)} 檔")
    return symbols, daily

def scan_once(symbols, daily, records, now=None, info=None):
    t0 = time.time()
    intraday, metas = fetch_charts(list(symbols.values()))
    now = now or datetime.now(TAIPEI)
    if info is not None:
        info['today'] = sum(1 for d in intraday.values() if len(d) and d.index[-1].date() == now.date())
    alerts = scan(now, intraday, metas, daily, records)
    save_wave_records(records)
    if alerts:
        send_alerts(alerts, now)
    print(f"{now:%H:%M:%S} 掃描 {len(intraday)} 檔，{time.time() - t0:.0f} 秒，新訊號 {len(alerts)}")
    return len(intraday)

def run_loop():
    if datetime.now(TAIPEI).time() >= LOOP_END:
        print("🏁 已經收盤，今天不用再跑。")
        return
    symbols, daily = load_market()
    if not symbols:
        print("⚠️ 抓不到股票清單，今天停止。")
        return
    records = load_wave_records()
    bad, warned = 0, False
    traded = False
    while True:
        now = datetime.now(TAIPEI)
        if now.time() >= LOOP_END:
            break
        if now.time() < LOOP_START:
            wait = (datetime.combine(now.date(), LOOP_START, TAIPEI) - now).total_seconds()
            time.sleep(min(max(wait, 1), 60))
            continue
        t0 = time.time()
        info = {}
        try:
            got = scan_once(symbols, daily, records, info=info)
        except Exception as exc:
            print(f"⚠️ 這輪掃描出錯 {type(exc).__name__}")
            got = 0
        if info.get('today'):
            traded = True
        elif not traded and now.time() >= dtime(9, 30) and got >= len(symbols) * 0.5:
            print("🛑 到 09:30 都沒有任何今天的成交，判定今天休市，結束。")
            break
        bad = 0 if got >= len(symbols) * 0.5 else bad + 1
        if bad >= 5 and not warned:
            send_telegram("⚠️ <b>Gemini 盤中即時監控雷達</b>\n即時報價連續 5 分鐘抓不到，暫時沒辦法通知，恢復後會再說。")
            warned = True
        elif bad == 0 and warned:
            send_telegram("✅ <b>Gemini 盤中即時監控雷達</b>\n即時報價恢復了，繼續監控。")
            warned = False
        time.sleep(max(5, SCAN_EVERY - (time.time() - t0)))
    print("🏁 收盤，今天結束。")

def main():
    if TEST_MSG:
        send_telegram("✅ <b>Gemini 盤中即時監控雷達</b>\n測試訊息：設定正常。\n交易日 09:00 起每分鐘掃一次（即時報價），每檔一天只通知首波一次。")
        print("📨 已發測試訊息")
        return
    if LOOP:
        if is_trading_day() is False:
            return
        print("🚀 啟動 Zig-Zag 波段轉折掃描（即時報價、每分鐘一次，跑到收盤）...")
        run_loop()
        return
    if not is_trading_session():
        return
    print("🚀 啟動 Zig-Zag 波段轉折掃描 (支援洗盤後多次發動)...")
    symbols, daily = load_market()
    scan_once(symbols, daily, load_wave_records())

if __name__ == '__main__':
    main()
