import streamlit as st
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, time
from streamlit_autorefresh import st_autorefresh

# ================= PAGE =================
st.set_page_config(
    page_title="Gold Dakoush AI",
    page_icon="🟡",
    layout="wide"
)

st_autorefresh(interval=1000, key="refresh")

# ================= STYLE =================
st.markdown("""
<style>
body { background:#0b0e11; color:white; }
.panel {
    background:#12161c;
    padding:18px;
    border-radius:16px;
    box-shadow:0 0 15px rgba(0,0,0,0.45);
}
.big { font-size:34px; font-weight:800; }
.buy { color:#00ff99; }
.sell { color:#ff5c5c; }
.wait { color:#cccccc; }
.badge {
    padding:8px 16px;
    border-radius:20px;
    font-size:14px;
    display:inline-block;
}
.green { background:#003d2b; color:#00ff99; }
.red { background:#3d0000; color:#ff5c5c; }
.yellow { background:#3d3300; color:#ffaa00; }
.blue { background:#002a3d; color:#66ccff; }
.gray { background:#1f2329; color:#cccccc; }
</style>
""", unsafe_allow_html=True)

# ================= ALERT =================
def browser_alert(msg):
    st.markdown(f"<script>alert('{msg}');</script>", unsafe_allow_html=True)

# ================= MT5 =================
@st.cache_resource
def init_mt5():
    return mt5.initialize()

if not init_mt5():
    st.error("❌ فشل الاتصال بـ MT5")
    st.stop()

SYMBOL = "XAUUSD"
mt5.symbol_select(SYMBOL, True)

# ================= DATA =================
def rates(tf, bars=300):
    data = mt5.copy_rates_from_pos(SYMBOL, tf, 0, bars)
    if data is None:
        return pd.DataFrame()
    return pd.DataFrame(data)

def rsi(df, p=14):
    d = df['close'].diff()
    g = d.clip(lower=0).rolling(p).mean()
    l = -d.clip(upper=0).rolling(p).mean()
    rs = g / l.replace(0, 1e-9)
    return (100 - 100 / (1 + rs)).iloc[-1]

def atr(df, p=14):
    return (df['high'] - df['low']).rolling(p).mean().iloc[-1]

tick = mt5.symbol_info_tick(SYMBOL)
price = tick.bid if tick else 0.0

m5  = rates(mt5.TIMEFRAME_M5)
m15 = rates(mt5.TIMEFRAME_M15)
h1  = rates(mt5.TIMEFRAME_H1)

if m15.empty or h1.empty:
    st.warning("⏳ البيانات غير مكتملة بعد – انتظر قليلًا")
    st.stop()

rsi_m5  = rsi(m5)
rsi_m15 = rsi(m15)
atr_v   = atr(m15)

ma_m15 = m15['close'].rolling(20).mean().iloc[-1]
ma_h1  = h1['close'].rolling(50).mean().iloc[-1]

# ================= SESSION =================
now = datetime.utcnow().time()

if time(0,0) <= now < time(7,0):
    session = "آسيا"
elif time(7,0) <= now < time(13,0):
    session = "لندن"
else:
    session = "نيويورك"

session_liquidity = session in ["لندن", "نيويورك"]

# ================= NEWS ENGINE (OPTION 4) =================
big_events = [
    {"name":"FED / FOMC","start":time(18,0),"end":time(19,0)},
    {"name":"CPI / Inflation","start":time(13,30),"end":time(14,30)},
    {"name":"Trump / Geopolitical","start":time(20,0),"end":time(21,0)}
]

event_now = None
for ev in big_events:
    if ev["start"] <= now <= ev["end"]:
        event_now = ev["name"]
        break

after_news_wait = False
if event_now is None:
    last_m15_time = datetime.utcfromtimestamp(m15.iloc[-1]['time'])
    if (datetime.utcnow() - last_m15_time).seconds < 900:
        after_news_wait = False

high_news = event_now is not None

# ================= TRAP DETECTION =================
last = m15.iloc[-1]
wick_down = min(last['open'], last['close']) - last['low']
wick_up   = last['high'] - max(last['open'], last['close'])
body = abs(last['close'] - last['open'])

bear_trap = wick_down > body * 1.6 and rsi_m15 > 45
bull_trap = wick_up   > body * 1.6 and rsi_m15 < 55

# ================= AI ENGINE =================
ai_conf = 50
ai_notes = []

if session_liquidity:
    ai_conf += 10
    ai_notes.append("سيولة عالية")

if abs(rsi_m15 - 50) > 10:
    ai_conf += 10
    ai_notes.append("زخم واضح")

if bear_trap or bull_trap:
    ai_conf -= 30
    ai_notes.append("فخ سعري")

if high_news:
    ai_conf -= 50
    ai_notes.append("حدث مؤثر جاري")

ai_conf = max(0, min(100, ai_conf))

# ================= TREND AUTHORITY =================
trend = "محايد"
if price > ma_h1:
    trend = "صاعد"
elif price < ma_h1:
    trend = "هابط"

# ================= DECISION =================
decision = "انتظار"
reason = "حماية رأس المال"

if not high_news and ai_conf >= 55:
    if trend == "صاعد" and price > ma_m15 and rsi_m5 > 50 and not bull_trap:
        decision = "شراء"
        reason = "ترند صاعد + تأكيد M15/M5"
    elif trend == "هابط" and price < ma_m15 and rsi_m5 < 50 and not bear_trap:
        decision = "بيع"
        reason = "ترند هابط + ضغط بيعي"

# ================= SESSION STATE =================
if "trade" not in st.session_state:
    st.session_state.trade = None

# ================= HEADER =================
st.markdown("## 🟡 Gold Dakoush AI")
st.caption("Institutional • AI • News-Aware • Trap-Proof")

c1,c2,c3,c4,c5 = st.columns(5)
c1.markdown(f"<div class='panel'><div>السعر</div><div class='big'>{price:.2f}</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='panel yellow'><div>RSI M15</div><div class='big'>{rsi_m15:.1f}</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='panel'><div>ATR</div><div class='big'>{atr_v:.2f}</div></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='panel'><div>الجلسة</div><div class='big'>{session}</div></div>", unsafe_allow_html=True)
c5.markdown(f"<div class='panel'><div>AI</div><div class='big'>{ai_conf}%</div></div>", unsafe_allow_html=True)

st.info(f"📊 القرار: **{decision}** | {reason} | {' • '.join(ai_notes) if ai_notes else 'سوق مستقر'}")

# ================= TRADE LOGIC =================
trade = st.session_state.trade

if decision in ["شراء","بيع"] and trade is None:
    entry = price
    sl = entry - atr_v if decision=="شراء" else entry + atr_v
    tp1 = entry + atr_v if decision=="شراء" else entry - atr_v
    tp2 = entry + atr_v*2 if decision=="شراء" else entry - atr_v*2
    tp3 = entry + atr_v*3 if decision=="شراء" else entry - atr_v*3

    st.session_state.trade = {
        "dir": decision,
        "entry": entry,
        "sl_base": sl,
        "sl_now": sl,
        "tp1": tp1,
        "tp2": tp2,
        "tp3": tp3,
        "hit_tp1": False
    }
    browser_alert(f"📌 صفقة {decision} مؤكدة – Gold Dakoush AI")

trade = st.session_state.trade

if trade:
    st.markdown("### 📌 حالة الصفقة")

    a,b,c,d,e = st.columns(5)
    a.markdown(f"<div class='badge blue'>Entry<br>{trade['entry']:.2f}</div>", unsafe_allow_html=True)
    b.markdown(f"<div class='badge green'>TP1<br>{trade['tp1']:.2f}</div>", unsafe_allow_html=True)
    c.markdown(f"<div class='badge green'>TP2<br>{trade['tp2']:.2f}</div>", unsafe_allow_html=True)
    d.markdown(f"<div class='badge green'>TP3<br>{trade['tp3']:.2f}</div>", unsafe_allow_html=True)
    e.markdown(f"<div class='badge red'>SL<br>{trade['sl_now']:.2f}</div>", unsafe_allow_html=True)

    if trade["dir"]=="شراء":
        if price >= trade["tp1"] and not trade["hit_tp1"]:
            trade["sl_now"] = trade["entry"]
            trade["hit_tp1"] = True
            browser_alert("🔐 TP1 تحقق – SL إلى الدخول")

        if price <= trade["sl_now"]:
            browser_alert("❌ خروج – إدارة مخاطر")
            st.session_state.trade = None

    if trade and trade["dir"]=="بيع":
        if price <= trade["tp1"] and not trade["hit_tp1"]:
            trade["sl_now"] = trade["entry"]
            trade["hit_tp1"] = True
            browser_alert("🔐 TP1 تحقق – SL إلى الدخول")

        if price >= trade["sl_now"]:
            browser_alert("❌ خروج – إدارة مخاطر")
            st.session_state.trade = None
