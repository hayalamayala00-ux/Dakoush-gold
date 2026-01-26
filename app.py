import streamlit as st
import yfinance as yf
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
</style>
""", unsafe_allow_html=True)

# ================= DATA =================
@st.cache_data(ttl=1)
def get_data(interval, period="2d"):
    df = yf.Ticker("XAUUSD=X").history(period=period, interval=interval)
    df = df.reset_index()
    df.rename(columns={
        "Open":"open","High":"high","Low":"low","Close":"close"
    }, inplace=True)
    return df

def rsi(df, p=14):
    d = df['close'].diff()
    g = d.clip(lower=0).rolling(p).mean()
    l = -d.clip(upper=0).rolling(p).mean()
    rs = g / l.replace(0, 1e-9)
    return (100 - 100 / (1 + rs)).iloc[-1]

def atr(df, p=14):
    return (df['high'] - df['low']).rolling(p).mean().iloc[-1]

# ================= FETCH =================
m5  = get_data("5m")
m15 = get_data("15m")
h1  = get_data("1h")

if m15.empty or h1.empty:
    st.warning("⏳ تحميل البيانات...")
    st.stop()

price = m5.iloc[-1]["close"]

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

session_liquidity = session in ["لندن","نيويورك"]

# ================= NEWS FILTER =================
news_windows = [
    (time(13,30), time(14,30)),
    (time(18,0), time(19,0)),
]
high_news = any(start <= now <= end for start,end in news_windows)

# ================= TRAPS =================
last = m15.iloc[-1]
wick_down = min(last['open'], last['close']) - last['low']
wick_up   = last['high'] - max(last['open'], last['close'])
body = abs(last['close'] - last['open'])

bear_trap = wick_down > body * 1.6 and rsi_m15 > 45
bull_trap = wick_up   > body * 1.6 and rsi_m15 < 55

# ================= AI ENGINE =================
ai_conf = 50
notes = []

if session_liquidity:
    ai_conf += 10; notes.append("سيولة عالية")

if abs(rsi_m15 - 50) > 10:
    ai_conf += 10; notes.append("زخم")

if bear_trap or bull_trap:
    ai_conf -= 30; notes.append("فخ سعري")

if high_news:
    ai_conf -= 50; notes.append("خبر قوي")

ai_conf = max(0,min(100,ai_conf))

# ================= TREND =================
trend = "محايد"
if price > ma_h1:
    trend = "صاعد"
elif price < ma_h1:
    trend = "هابط"

# ================= DECISION =================
decision = "انتظار"
reason = "حماية رأس المال"

if not high_news and ai_conf >= 55:
    if trend=="صاعد" and price>ma_m15 and rsi_m5>50 and not bull_trap:
        decision="شراء"; reason="ترند صاعد + تأكيد"
    elif trend=="هابط" and price<ma_m15 and rsi_m5<50 and not bear_trap:
        decision="بيع"; reason="ترند هابط + ضغط"

# ================= SESSION STATE =================
if "trade" not in st.session_state:
    st.session_state.trade = None

# ================= UI =================
st.markdown("## 🟡 Gold Dakoush AI")
st.caption("AI • Smart Money • Near-Live")

c1,c2,c3,c4,c5 = st.columns(5)
c1.markdown(f"<div class='panel'><div>السعر</div><div class='big'>{price:.2f}</div></div>",unsafe_allow_html=True)
c2.markdown(f"<div class='panel yellow'><div>RSI M15</div><div class='big'>{rsi_m15:.1f}</div></div>",unsafe_allow_html=True)
c3.markdown(f"<div class='panel'><div>ATR</div><div class='big'>{atr_v:.2f}</div></div>",unsafe_allow_html=True)
c4.markdown(f"<div class='panel'><div>الجلسة</div><div class='big'>{session}</div></div>",unsafe_allow_html=True)
c5.markdown(f"<div class='panel'><div>AI</div><div class='big'>{ai_conf}%</div></div>",unsafe_allow_html=True)

st.info(f"📊 القرار: **{decision}** | {reason} | {' • '.join(notes) if notes else 'سوق هادئ'}")

# ================= TRADE SIM =================
trade = st.session_state.trade

if decision in ["شراء","بيع"] and trade is None:
    entry = price
    sl = entry - atr_v if decision=="شراء" else entry + atr_v
    tp1 = entry + atr_v if decision=="شراء" else entry - atr_v

    st.session_state.trade = {
        "dir":decision,
        "entry":entry,
        "sl":sl,
        "tp1":tp1,
        "hit":False
    }

trade = st.session_state.trade

if trade:
    st.markdown("### 📌 صفقة افتراضية")
    st.write(trade)

    if trade["dir"]=="شراء":
        if price>=trade["tp1"] and not trade["hit"]:
            trade["sl"]=trade["entry"]; trade["hit"]=True
        if price<=trade["sl"]:
            st.session_state.trade=None

    if trade and trade["dir"]=="بيع":
        if price<=trade["tp1"] and not trade["hit"]:
            trade["sl"]=trade["entry"]; trade["hit"]=True
        if price>=trade["sl"]:
            st.session_state.trade=None
