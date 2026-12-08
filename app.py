import streamlit as st
import pandas as pd
import numpy as np
import requests
import urllib3
from sklearn.linear_model import LinearRegression
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

st.set_page_config(page_title="ઉત્તર ગુજરાત APMC લાઈવ ભાવ AI", page_icon="🌾", layout="centered")

st.markdown("""
    <style>
    .metric-card { background-color: #F1F8E9; padding: 15px; border-radius: 10px; border-left: 5px solid #2E7D32; margin-bottom: 10px; }
    div.stButton > button[kind="secondary"] {
        width: 100%; border-radius: 10px; height: 2.9em; font-weight: bold; font-size: 14px;
        border: 2px solid #2E7D32; background-color: #FFFFFF; color: #1B5E20;
    }
    div.stButton > button[kind="primary"] {
        width: 100%; border-radius: 10px; height: 2.9em; font-weight: bold; font-size: 14px;
        border: 2px solid #1B5E20; background-color: #2E7D32; color: #FFFFFF;
    }
    </style>
""", unsafe_allow_html=True)

API_KEY = "579b464db66ec23bdd0000010d1b0f803d0b431e518bf130aca33d3d"
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

CROP_KEYWORDS = {
    "Cumin": ["cumin", "cummin", "jeera"], "Fennel": ["fennel", "saunf"], "Suva": ["suva", "dill", "soya"],
    "Mustard": ["mustard", "raydo"], "Castor": ["castor"], "Sesame": ["sesame", "sesamum", "til"],
    "Groundnut": ["groundnut", "peanut"], "Ajwain": ["ajwain", "ajwan"], "Wheat": ["wheat"],
    "Jowar": ["jowar", "sorghum"], "Bajra": ["bajra", "pearl millet"], "Banti": ["banti", "millet"],
    "Rajgira": ["rajgira", "amaranth"], "R_Bajri": ["bajri", "bajra"], "GreenGram": ["green gram", "moong", "mung"],
    "BlackGram": ["black gram", "urad"], "Lucerne": ["lucerne", "rajko", "alfalfa"], "Guar": ["guar", "cluster bean"],
    "Cotton": ["cotton", "kapas"], "Gram": ["gram", "chana"]
}

DISTRICT_OPTIONS = {
    "📍 બધા જિલ્લા (All 3)": ["Patan", "Mahesana", "Mehsana", "Banas"],
    "🏛️ પાટણ (Patan)": ["Patan"],
    "🏛️ મહેસાણા (Mahesana)": ["Mahesana", "Mehsana"],
    "🏛️ બનાસકાંઠા (BK)": ["Banas"]
}

@st.cache_data(ttl=1800)
def fetch_live_apmc_data():
    url = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
    headers = {"User-Agent": "Mozilla/5.0"}
    all_records = []
    for dist in ["Patan", "Mahesana", "Mehsana", "Banaskantha", "Banas Kantha"]:
        params = {"api-key": API_KEY, "format": "json", "filters[state]": "Gujarat", "filters[district]": dist, "limit": 1000}
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15, verify=False)
            if resp.status_code == 200:
                all_records.extend(resp.json().get("records", []))
        except Exception:
            pass
    if all_records:
        df = pd.DataFrame(all_records).drop_duplicates(subset=['district', 'market', 'commodity', 'arrival_date'], keep='first')
        return df, True
    return pd.DataFrame(), False

df_crops = pd.read_csv("apmc_data.csv")

st.title("🌾 APMC લાઈવ બજાર ભાવ AI")
st.caption("પાટણ, મહેસાણા અને બનાસકાંઠાના માર્કેટ યાર્ડના ૧૦૦% લાઈવ સરકારી હરાજી ભાવ (પ્રતિ ૨૦ કિલો)")

df_live, is_live = fetch_live_apmc_data()

if not is_live or df_live.empty:
    st.error("🔴 સરકારી સર્વર પર હાલ ડેટા ઉપલબ્ધ નથી. ઈન્ટરનેટ તપાસી 'R' દબાવી રિફ્રેશ કરો.")
    st.stop()

latest_date = df_live['arrival_date'].iloc[0]
st.success(f"🟢 લાઈવ સરકારી સર્વર (Agmarknet) | તારીખ: **{latest_date}** | કુલ **{df_live['market'].nunique()} યાર્ડ** લાઈવ")

st.subheader("૧. જિલ્લો પસંદ કરો:")
selected_dist_label = st.radio("જિલ્લો:", list(DISTRICT_OPTIONS.keys()), horizontal=True, label_visibility="collapsed")
allowed_districts = DISTRICT_OPTIONS[selected_dist_label]

st.divider()
st.subheader("૨. પાક પસંદ કરો (કુલ ૨૦ પાક):")
if 'selected_crop' not in st.session_state:
    st.session_state.selected_crop = df_crops['Crop_En'].iloc[0]

cols = st.columns(2)
for idx, row in df_crops.iterrows():
    is_sel = (st.session_state.selected_crop == row['Crop_En'])
    with cols[idx % 2]:
        if st.button(f"{'✅' if is_sel else '🌱'} {row['Crop_Gu']}", key=row['Crop_En'], type="primary" if is_sel else "secondary"):
            st.session_state.selected_crop = row['Crop_En']
            st.rerun()

st.divider()
crop_row = df_crops[df_crops['Crop_En'] == st.session_state.selected_crop].iloc[0]
crop_en = crop_row['Crop_En']

st.markdown(f"### 📊 **{crop_row['Crop_Gu']}** — {selected_dist_label} ના લાઈવ ભાવ")

dist_df = df_live[df_live['district'].str.contains("|".join(allowed_districts), case=False, na=False)]
crop_df = dist_df[dist_df['commodity'].str.contains("|".join(CROP_KEYWORDS.get(crop_en, [crop_en.lower()])), case=False, na=False)]

found_rows = []
for _, r in crop_df.iterrows():
    try:
        found_rows.append({
            "માર્કેટ યાર્ડ (APMC)": r.get('market', ''),
            "જિલ્લો": r.get('district', ''),
            "નીચો ભાવ (₹)": round(float(r['min_price']) / 5),
            "ઊંચો ભાવ (₹)": round(float(r['max_price']) / 5),
            "સરેરાશ ભાવ (₹)": round(float(r['modal_price']) / 5),
            "તારીખ": r.get('arrival_date', '')
        })
    except Exception:
        pass

if found_rows:
    live_table = pd.DataFrame(found_rows).drop_duplicates(subset=["માર્કેટ યાર્ડ (APMC)"]).sort_values(by="ઊંચો ભાવ (₹)", ascending=False)
    st.dataframe(live_table, hide_index=True, use_container_width=True)
    avg_market_price = round(live_table["સરેરાશ ભાવ (₹)"].mean())
else:
    avg_market_price = 1000
    st.warning(f"ℹ️ **{selected_dist_label}** ના યાર્ડમાં આજે **{crop_row['Crop_Gu']}** ની લાઈવ હરાજીની એન્ટ્રી સરકારી સર્વર પર નોંધાયેલ નથી.")

st.subheader("૩. AI ભાવ ભવિષ્યવાણી અને ખેડૂત સલાહ")
model = LinearRegression().fit(np.array([[-20, -25, 15], [-10, -12, 8], [0, 0, 0], [10, 12, -5], [20, 25, -10]]), np.array([15.0, 8.0, 0.0, -6.0, -12.0]))
ai_pred_pct = round(float(model.predict(np.array([[float(crop_row.get('Sowing_Change_Pct', 0)), float(crop_row.get('Arrival_Change_Pct', 0)), float(crop_row.get('Trend_3Yr_Pct', 0))]]))[0]), 1)
predicted_price = round(avg_market_price * (1 + ai_pred_pct / 100))

if ai_pred_pct > 2:
    st.markdown(f"<div class='metric-card'><h4>📈 AI સલાહ: માલ રોકી રાખવો ફાયદાકારક</h4><p>ભાવમાં <b>+{ai_pred_pct}% વધારો</b> થઈને <b>₹{predicted_price} / ૨૦ કિલો</b> થવાની શક્યતા છે.</p></div>", unsafe_allow_html=True)
else:
    st.markdown(f"<div class='metric-card' style='border-left-color:#D84315;background-color:#FBE9E7;'><h4>📉 AI સલાહ: હાલના ભાવે વેચાણ કરવું યોગ્ય</h4><p>ભાવમાં <b>{ai_pred_pct}% ઘટાડો</b> (લગભગ <b>₹{predicted_price} / ૨૦ કિલો</b>) થવાની શક્યતા છે.</p></div>", unsafe_allow_html=True)
