import streamlit as st
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime, time
from streamlit_autorefresh import st_autorefresh

# ================= إعداد الصفحة والستايل =================
st.set_page_config(page_title="Gold Dakoush AI", page_icon="🟡", layout="wide")
st_autorefresh(interval=2000, key="refresh")

st.markdown("""
<style>
    body { background:#0b0e11; color:white; }
    .panel { background:#12161c; padding:15px; border-radius:12px; border: 1px solid #2d333b; text-align:center; }
    .big { font-size:24px; font-weight:800; }
    .ticker { background: #1e2329; padding: 12px; border-radius: 8px; border-left: 5px solid #00d4ff; margin-bottom: 15px; }
    .entry-box { background:#002a3d; padding:10px; border-radius:8px; border: 1px solid #66ccff; color:#66ccff; }
    .tp-box { background:#003d2b; padding:10px; border-radius:8px; border: 1px solid #00ff99; color:#00ff99; }
    .sl-box { background:#3d0000; padding:10px; border-radius:8px; border: 1px solid #ff5c5c; color:#ff5c5c; }
    .session-badge { background:#1f2329; color:#cccccc; padding:5px 12px; border-radius:10px; font-size:13px; border: 1px solid #333; }
</style>
""", unsafe_allow_html=True)

# ================= الاتصال بـ MT5 =================
if not mt5.initialize():
    st.error("❌ Connection Failed | فشل الاتصال")
    st.stop()

SYMBOL = "XAUUSD"
mt5.symbol_select(SYMBOL, True)

# ================= محرك البيانات الهجين (M5, M15, H1) =================
def get_data(tf, bars=200):
    d = mt5.copy_rates_from_pos(SYMBOL, tf, 0, bars)
    return pd.DataFrame(d) if d is not None else pd.DataFrame()

m5 = get_data(mt5.TIMEFRAME_M5)
m15 = get_data(mt5.TIMEFRAME_M15)
h1 = get_data(mt5.TIMEFRAME_H1)
tick = mt5.symbol_info_tick(SYMBOL)
price = tick.bid if tick else 0.0

# حساب المؤشرات للفريمات الثلاثة
rsi_m5 = (lambda d: (100 - 100 / (1 + (d['close'].diff().clip(lower=0).rolling(14).mean() / -d['close'].diff().clip(upper=0).rolling(14).mean()).replace(0, 1e-9))).iloc[-1])(m5)
rsi_m15 = (lambda d: (100 - 100 / (1 + (d['close'].diff().clip(lower=0).rolling(14).mean() / -d['close'].diff().clip(upper=0).rolling(14).mean()).replace(0, 1e-9))).iloc[-1])(m15)
ma_h1 = h1['close'].rolling(50).mean().iloc[-1]
ma_m15 = m15['close'].rolling(20).mean().iloc[-1]
atr_v = (m15['high'] - m15['low']).rolling(14).mean().iloc[-1]

# ================= الجلسة والسيولة =================
now = datetime.utcnow().time()
if time(0,0) <= now < time(7,0): session, liq = ("Asia | آسيا", "Low | منخفضة")
elif time(7,0) <= now < time(13,0): session, liq = ("London | لندن", "High | عالية")
else: session, liq = ("NY | نيويورك", "Extreme | قصوى")

# ================= ربط المؤشرات لاتخاذ القرار =================
trend_h1 = "UP / صاعد" if price > ma_h1 else "DOWN / هابط"
trend_m15 = "UP / صاعد" if price > ma_m15 else "DOWN / هابط"

# منطق انتخاب التوصية (Hybrid Logic)
decision = "WAIT / انتظار"
ai_score = 50

# شروط الشراء: H1 صاعد + M15 صاعد + M5 ليس في تشبع شرائي
if trend_h1 == "UP / صاعد" and trend_m15 == "UP / صاعد":
    ai_score = 85
    if rsi_m5 < 60: # نقطة دخول آمنة على M5
        decision = "BUY / شراء"

# شروط البيع: H1 هابط + M15 هابط + M5 ليس في تشبع بيعي
elif trend_h1 == "DOWN / هابط" and trend_m15 == "DOWN / هابط":
    ai_score = 85
    if rsi_m5 > 40: # نقطة دخول آمنة على M5
        decision = "SELL / بيع"

# ================= واجهة المستخدم UI =================
st.title("🟡 DAKOUSH GOLD AI")

# صف الجلسة والسيولة
st.markdown(f"<div style='display:flex; gap:10px; margin-bottom:10px;'><span class='session-badge'>Session: {session}</span><span class='session-badge'>Liquidity: {liq}</span></div>", unsafe_allow_html=True)

# شريط التحليل الهجين
st.markdown(f"<div class='ticker'>🔍 <b>Analysis (M5/M15/H1):</b> الترند العام {trend_h1} | فريم M15 {trend_m15} | RSI M5: {rsi_m5:.1f}</div>", unsafe_allow_html=True)

# المربعات الرئيسية
c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"<div class='panel'>Price | السعر<div class='big' style='color:#00d4ff'>{price:.2f}</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='panel'>AI Win Score<div class='big' style='color:#00ff99'>{ai_score}%</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='panel'>RSI M15<div class='big'>{rsi_m15:.1f}</div></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='panel'>Status | الحالة<div class='big' style='color:#ffaa00'>{decision}</div></div>", unsafe_allow_html=True)

# ================= نظام التوصية ونقطة الدخول =================
if "trade" not in st.session_state: st.session_state.trade = None

if ("BUY" in decision or "SELL" in decision) and st.session_state.trade is None:
    dist = atr_v * 1.8
    st.session_state.trade = {
        "type": decision, "entry": price,
        "tp1": price + dist if "BUY" in decision else price - dist,
        "tp2": price + dist*2 if "BUY" in decision else price - dist*2,
        "tp3": price + dist*3 if "BUY" in decision else price - dist*3,
        "sl": price - dist if "BUY" in decision else price + dist
    }

if st.session_state.trade:
    t = st.session_state.trade
    st.markdown("---")
    st.markdown("### 🎯 Signal Strategy | استراتيجية الصفقة")
    
    row1 = st.columns(3)
    row1[0].markdown(f"<div class='entry-box'>Entry Point | نقطة الدخول<br><b style='font-size:22px'>{t['entry']:.2f}</b></div>", unsafe_allow_html=True)
    row1[1].markdown(f"<div class='sl-box'>Initial SL | وقف الخسارة<br><b style='font-size:22px'>{t['sl']:.2f}</b></div>", unsafe_allow_html=True)
    
    # الوقف المتحرك الديناميكي
    tsl = t['entry'] if (("BUY" in t['type'] and price > t['tp1']) or ("SELL" in t['type'] and price < t['tp1'])) else t['sl']
    row1[2].markdown(f"<div style='background:#332b00; padding:10px; border-radius:8px; border:1px solid #ffaa00; color:#ffaa00;'>Trailing SL | الوقف المتحرك<br><b style='font-size:22px'>{tsl:.2f}</b></div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    row2 = st.columns(3)
    row2[0].markdown(f"<div class='tp-box'>Target 1 | هدف ١<br><b>{t['tp1']:.2f}</b></div>", unsafe_allow_html=True)
    row2[1].markdown(f"<div class='tp-box'>Target 2 | هدف ٢<br><b>{t['tp2']:.2f}</b></div>", unsafe_allow_html=True)
    row2[2].markdown(f"<div class='tp-box'>Target 3 | هدف ٣<br><b>{t['tp3']:.2f}</b></div>", unsafe_allow_html=True)

    if st.button("Close Recommendation | إغلاق"): st.session_state.trade = None

# ================= القائمة الجانبية =================
st.sidebar.header("🧠 AI Monitoring")
st.sidebar.write(f"H1 Trend: {trend_h1}")
st.sidebar.write(f"M15 Trend: {trend_m15}")
st.sidebar.write(f"M5 RSI: {rsi_m5:.1f}")
st.sidebar.markdown("---")
st.sidebar.caption("Dakoush Gold AI")
