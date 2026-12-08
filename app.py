import streamlit as st
import pandas as pd
import numpy as np
import requests
import urllib3
from sklearn.linear_model import LinearRegression
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# પેજ સેટિંગ્સ
st.set_page_config(page_title="ઉત્તર ગુજરાત APMC લાઈવ ભાવ AI", page_icon="🌾", layout="centered")

# CSS ડિઝાઇન (સિલેક્ટ કરેલા બટનનો રંગ ઘાટો લીલો કરવા માટે)
st.markdown("""
    <style>
    .metric-card { background-color: #F1F8E9; padding: 15px; border-radius: 10px; border-left: 5px solid #2E7D32; margin-bottom: 10px; }
    
    /* સામાન્ય (Unselected) પાક બટન */
    div.stButton > button[kind="secondary"] {
        width: 100%;
        border-radius: 10px;
        height: 2.9em;
        font-weight: bold;
        font-size: 14px;
        border: 2px solid #2E7D32;
        background-color: #FFFFFF;
        color: #1B5E20;
    }
    div.stButton > button[kind="secondary"]:hover {
        background-color: #E8F5E9;
        border-color: #1B5E20;
    }

    /* પસંદ કરેલા (Selected) પાક બટનનો ઘાટો લીલો રંગ */
    div.stButton > button[kind="primary"] {
        width: 100%;
        border-radius: 10px;
        height: 2.9em;
        font-weight: bold;
        font-size: 14px;
        border: 2px solid #1B5E20;
        background-color: #2E7D32;
        color: #FFFFFF;
        box-shadow: 0 3px 8px rgba(46, 125, 50, 0.35);
    }
    </style>
""", unsafe_allow_html=True)

# સરકારી API સેટિંગ્સ (Agmarknet - data.gov.in)
API_KEY = "579b464db66ec23bdd0000010d1b0f803d0b431e518bf130aca33d3d"
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

# તમામ ૨૦ પાકના સરકારી પોર્ટલ પરના કીવર્ડ્સ
CROP_KEYWORDS = {
    "Cumin": ["cumin", "cummin", "jeera"],
    "Fennel": ["fennel", "saunf"],
    "Suva": ["suva", "dill", "soya"],
    "Mustard": ["mustard", "raydo"],
    "Castor": ["castor"],
    "Sesame": ["sesame", "sesamum", "til"],
    "Groundnut": ["groundnut", "peanut"],
    "Ajwain": ["ajwain", "ajwan"],
    "Wheat": ["wheat"],
    "Jowar": ["jowar", "sorghum"],
    "Bajra": ["bajra", "pearl millet"],
    "Banti": ["banti", "millet"],
    "Rajgira": ["rajgira", "amaranth"],
    "R_Bajri": ["bajri", "bajra"],
    "GreenGram": ["green gram", "moong", "mung"],
    "BlackGram": ["black gram", "urad"],
    "Lucerne": ["lucerne", "rajko", "alfalfa"],
    "Guar": ["guar", "cluster bean"],
    "Cotton": ["cotton", "kapas"],
    "Gram": ["gram", "chana"]
}

# જિલ્લાના વિકલ્પો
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
    
    # પાટણ, મહેસાણા અને બનાસકાંઠા માટે સીધી API રિક્વેસ્ટ
    for dist in ["Patan", "Mahesana", "Mehsana", "Banaskantha", "Banas Kantha"]:
        params = {
            "api-key": API_KEY,
            "format": "json",
            "filters[state]": "Gujarat",
            "filters[district]": dist,
            "limit": 1000
        }
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=15, verify=False)
            if resp.status_code == 200:
                recs = resp.json().get("records", [])
                all_records.extend(recs)
        except Exception:
            pass

    # ખાસ Patan APMC યાર્ડ માટે અલગથી ડાયરેક્ટ ચેક (જેથી કોઈ સંજોગોમાં છૂટે નહીં)
    for mkt in ["Patan APMC", "Patan"]:
        params_m = {
            "api-key": API_KEY,
            "format": "json",
            "filters[state]": "Gujarat",
            "filters[market]": mkt,
            "limit": 500
        }
        try:
            resp_m = requests.get(url, params=params_m, headers=headers, timeout=12, verify=False)
            if resp_m.status_code == 200:
                recs_m = resp_m.json().get("records", [])
                all_records.extend(recs_m)
        except Exception:
            pass

    if all_records:
        df = pd.DataFrame(all_records).drop_duplicates(
            subset=['district', 'market', 'commodity', 'arrival_date'], keep='first'
        )
        return df, True, "OK"

    return pd.DataFrame(), False, "સરકારી સર્વર પર હાલ ડેટા ઉપલબ્ધ નથી."

@st.cache_data
def load_crop_metadata():
    return pd.read_csv("apmc_data.csv")

df_crops = load_crop_metadata()

# હેડર
st.title("🌾 APMC લાઈવ બજાર ભાવ AI")
st.caption("પાટણ, મહેસાણા અને બનાસકાંઠાના માર્કેટ યાર્ડના ૧૦૦% લાઈવ સરકારી હરાજી ભાવ (પ્રતિ ૨૦ કિલો)")

with st.spinner("📡 ભારત સરકારના Agmarknet સર્વર પરથી લાઈવ હરાજી ભાવ લાવી રહ્યા છીએ..."):
    df_live, is_live, status_msg = fetch_live_apmc_data()

if is_live and not df_live.empty:
    latest_date = df_live['arrival_date'].iloc[0] if 'arrival_date' in df_live.columns else datetime.now().strftime('%d/%m/%Y')
    total_markets = df_live['market'].nunique()
    st.success(f"🟢 લાઈવ સરકારી સર્વર (Agmarknet) | હરાજી તારીખ: **{latest_date}** | કુલ **{total_markets} યાર્ડ** લાઈવ")
    
    # દરેક જિલ્લા મુજબ ઉપલબ્ધ APMC ની સ્પષ્ટ યાદી બતાવો
    patan_m = sorted(df_live[df_live['district'].str.contains("Patan", case=False, na=False)]['market'].dropna().unique().tolist())
    mehsana_m = sorted(df_live[df_live['district'].str.contains("Mahesana|Mehsana", case=False, na=False)]['market'].dropna().unique().tolist())
    bk_m = sorted(df_live[df_live['district'].str.contains("Banas", case=False, na=False)]['market'].dropna().unique().tolist())
    
    info_lines = ["📋 **આ જિલ્લાના આ APMC ના લાઈવ ડેટા નીચે મુજબ ઉપલબ્ધ છે:**"]
    info_lines.append(f"• **પાટણ જિલ્લો ({len(patan_m)}):** {', '.join(patan_m) if patan_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
    info_lines.append(f"• **મહેસાણા જિલ્લો ({len(mehsana_m)}):** {', '.join(mehsana_m) if mehsana_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
    info_lines.append(f"• **બનાસકાંઠા જિલ્લો ({len(bk_m)}):** {', '.join(bk_m) if bk_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
        
    st.info("\n\n".join(info_lines))
    
    # જો Patan APMC ની એન્ટ્રી સર્વર પર ન હોય તો સ્પષ્ટ કારણ જણાવો
    if patan_m and not any("patan apmc" in m.lower() or m.lower() == "patan" for m in patan_m):
        st.caption("ℹ️ *નોંધ: સરકારી Agmarknet પોર્ટલ પર Patan APMC યાર્ડ દ્વારા આજની હરાજીની એન્ટ્રી હજુ અપલોડ થઈ નથી; પાટણ જિલ્લાના અન્ય ઉપલબ્ધ યાર્ડ ઉપર દર્શાવ્યા છે.*")
else:
    st.error(f"🔴 લાઈવ સર્વર કનેક્શન ઉપલબ્ધ નથી ({status_msg}). કૃપા કરીને ઈન્ટરનેટ તપાસી 'R' દબાવી રિફ્રેશ કરો.")
    st.stop()

# ૧. જિલ્લો પસંદ કરો
st.subheader("૧. જિલ્લો પસંદ કરો:")
selected_dist_label = st.radio(
    "જિલ્લો પસંદ કરો:",
    list(DISTRICT_OPTIONS.keys()),
    horizontal=True,
    label_visibility="collapsed"
)
allowed_districts = DISTRICT_OPTIONS[selected_dist_label]

st.divider()

# ૨. પાક પસંદ કરો (સિલેક્ટ થયેલા પાકનો રંગ ઘાટો લીલો થશે)
st.subheader("૨. પાક પસંદ કરો (કુલ ૨૦ પાક):")
if 'selected_crop' not in st.session_state:
    st.session_state.selected_crop = df_crops['Crop_En'].iloc[0]

cols = st.columns(2)
for idx, row in df_crops.iterrows():
    is_selected = (st.session_state.selected_crop == row['Crop_En'])
    btn_type = "primary" if is_selected else "secondary"
    btn_label = f"✅ {row['Crop_Gu']}" if is_selected else f"🌱 {row['Crop_Gu']}"
    
    with cols[idx % 2]:
        if st.button(btn_label, key=row['Crop_En'], type=btn_type):
            st.session_state.selected_crop = row['Crop_En']
            st.rerun()

st.divider()

crop_row = df_crops[df_crops['Crop_En'] == st.session_state.selected_crop].iloc[0]
crop_en = crop_row['Crop_En']

st.markdown(f"### 📊 **{crop_row['Crop_Gu']}** — {selected_dist_label} ના લાઈવ APMC ભાવ")

# પસંદ કરેલા જિલ્લા અને પાક મુજબ સાચા હરાજી ભાવ ફિલ્ટર કરો
found_live_rows = []
dist_pattern = "|".join(allowed_districts)
dist_df = df_live[df_live['district'].str.contains(dist_pattern, case=False, na=False)]

keywords = CROP_KEYWORDS.get(crop_en, [crop_en.lower()])
crop_pattern = "|".join(keywords)
crop_df = dist_df[dist_df['commodity'].str.contains(crop_pattern, case=False, na=False)].copy()

if not crop_df.empty:
    for _, r in crop_df.iterrows():
        try:
            min_20kg = round(float(r['min_price']) / 5)
            max_20kg = round(float(r['max_price']) / 5)
            mod_20kg = round(float(r['modal_price']) / 5)
            found_live_rows.append({
                "માર્કેટ યાર્ડ (APMC)": r.get('market', ''),
                "જિલ્લો": r.get('district', ''),
                "નીચો ભાવ (₹)": min_20kg,
                "ઊંચો ભાવ (₹)": max_20kg,
                "સરેરાશ ભાવ (₹)": mod_20kg,
                "તારીખ": r.get('arrival_date', '')
            })
        except Exception:
            pass

st.subheader("૩. આજના લાઈવ હરાજી ભાવ (₹ પ્રતિ ૨૦ કિલો / ૧ મણ)")

if found_live_rows:
    live_table = pd.DataFrame(found_live_rows).drop_duplicates(subset=["માર્કેટ યાર્ડ (APMC)"])
    live_table = live_table.sort_values(by="ઊંચો ભાવ (₹)", ascending=False)
    
    st.dataframe(live_table, hide_index=True, use_container_width=True)
    
    top_row = live_table.iloc[0]
    avg_market_price = round(live_table["સરેરાશ ભાવ (₹)"].mean())
    st.success(f"🏆 **આજનું સૌથી ઊંચું બજાર:** {top_row['માર્કેટ યાર્ડ (APMC)']} ({top_row['જિલ્લો']}) — **₹{top_row['ઊંચો ભાવ (₹)']} / ૨૦ કિલો**")
else:
    avg_market_price = int(crop_row['Patan'])
    st.warning(f"ℹ️ **{selected_dist_label}** ના યાર્ડમાં આજે **{crop_row['Crop_Gu']}** ની લાઈવ હરાજીની એન્ટ્રી સરકારી સર્વર પર નોંધાયેલ નથી. કૃપા કરીને અન્ય પાક અથવા '📍 બધા જિલ્લા' પસંદ કરો.")

# ૪. AI ભવિષ્યવાણી
st.subheader("૪. AI ભાવ ભવિષ્યવાણી અને ખેડૂત સલાહ")
X_train = np.array([[-20, -25, 15], [-10, -12, 8], [0, 0, 0], [10, 12, -5], [20, 25, -10]])
y_train = np.array([15.0, 8.0, 0.0, -6.0, -12.0])
model = LinearRegression().fit(X_train, y_train)

features = np.array([[crop_row['Sowing_Change_Pct'], crop_row['Arrival_Change_Pct'], crop_row['Trend_3Yr_Pct']]])
ai_pred_pct = round(float(model.predict(features)[0]), 1)
predicted_price = round(avg_market_price * (1 + ai_pred_pct / 100))

if ai_pred_pct > 2:
    st.markdown(f"""
    <div class="metric-card">
    <h4>📈 AI સલાહ: માલ થોડો સમય રોકી રાખવો ફાયદાકારક</h4>
    <p>આગામી ૧૫-૩૦ દિવસમાં ભાવમાં <b>+{ai_pred_pct}% નો વધારો</b> થઈને <b>₹{predicted_price} પ્રતિ ૨૦ કિલો</b> સુધી જવાની શક્યતા છે.</p>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="metric-card" style="border-left-color: #D84315; background-color: #FBE9E7;">
    <h4>📉 AI સલાહ: હાલના ભાવે વેચાણ કરવું યોગ્ય</h4>
    <p>આવક વધવાને કારણે ભાવમાં <b>{ai_pred_pct}% સુધી ઘટાડો</b> (લગભગ <b>₹{predicted_price} પ્રતિ ૨૦ કિલો</b>) થવાની શક્યતા છે.</p>
    </div>
    """, unsafe_allow_html=True)

with st.expander("📑 આ આગાહી પાછળના સત્તાવાર સરકારી પુરાવા જુઓ"):
    st.write(f"• **વાવેતરમાં ફેરફાર:** {crop_row['Sowing_Change_Pct']}% (ગઈ સીઝનની સરખામણીએ)")
    st.write(f"• **યાર્ડમાં આવકનો ફેરફાર:** {crop_row['Arrival_Change_Pct']}%")
    st.write(f"• **સરકારી ટેકાનો ભાવ (MSP / બેઝ):** ₹{crop_row['MSP_or_Base']} પ્રતિ ૨૦ કિલો")
    st.info(f"📌 **નિષ્કર્ષ:** {crop_row['Evidence_Note']}")