import streamlit as st
import MetaTrader5 as mt5
import pandas as pd
from main import get_enriched_data # استدعاء المحرك الذي بنيناه

st.set_page_config(page_title="Gold AI Dashboard", layout="wide")

st.title("🏆 غرفة عمليات الذهب العبقرية")
st.write("تحليل لحظي يجمع بين السعر، السيولة، والمؤشرات الفنية")

# زر لتحديث البيانات
if st.button('تحديث البيانات الآن'):
    df = get_enriched_data()
    
    if df is not None:
        last = df.iloc[-1]
        
        # الصف الأول: كروت الحالة
        col1, col2, col3 = st.columns(3)
        col1.metric("سعر الذهب الحالي", f"${last['close']}")
        col2.metric("مؤشر RSI", f"{last['RSI']:.2f}")
        col3.metric("حجم التداول", f"{last['tick_volume']}")

        # تحليل السيولة
        st.subheader("📊 تحليل تدفق السيولة")
        if last['tick_volume'] > last['Vol_Avg']:
            st.success(f"السيولة عالية حالياً ({last['tick_volume']}) - الكسر حقيقي")
        else:
            st.warning("السيولة ضعيفة - احذر من الأفخاخ السعرية")

        # عرض الجدول الفني
        st.subheader("📋 بيانات الشموع الأخيرة")
        st.dataframe(df[['time', 'close', 'EMA_8', 'EMA_21', 'RSI']].tail(10))
    else:
        st.error("فشل الاتصال بالمنصة، تأكد من فتح MT5")

st.sidebar.info("نظام تداول الذهب - الخطوة الأولى: التأسيس")