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

# CSS ડિઝાઇન
st.markdown("""
    <style>
    .metric-card { background-color: #F1F8E9; padding: 15px; border-radius: 10px; border-left: 5px solid #2E7D32; margin-bottom: 10px; }
    div.stButton > button[kind="secondary"] {
        width: 100%; border-radius: 10px; height: 2.9em; font-weight: bold; font-size: 14px;
        border: 2px solid #2E7D32; background-color: #FFFFFF; color: #1B5E20;
    }
    div.stButton > button[kind="secondary"]:hover { background-color: #E8F5E9; border-color: #1B5E20; }
    div.stButton > button[kind="primary"] {
        width: 100%; border-radius: 10px; height: 2.9em; font-weight: bold; font-size: 14px;
        border: 2px solid #1B5E20; background-color: #2E7D32; color: #FFFFFF;
        box-shadow: 0 3px 8px rgba(46, 125, 50, 0.35);
    }
    </style>
""", unsafe_allow_html=True)

# સરકારી API સેટિંગ્સ (Agmarknet - data.gov.in)
API_KEY = "579b464db66ec23bdd0000010d1b0f803d0b431e518bf130aca33d3d"
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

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

DISTRICT_OPTIONS = {
    "📍 બધા જિલ્લા (All 3)": ["Patan", "Mahesana", "Mehsana", "Banas"],
    "🏛️ પાટણ (Patan)": ["Patan"],
    "🏛️ મહેસાણા (Mahesana)": ["Mahesana", "Mehsana"],
    "🏛️ બનાસકાંઠા (BK)": ["Banas"]
}

@st.cache_data(ttl=1800)
def fetch_live_apmc_data():
    url = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json"
    }
    all_records = []
    
    try:
        params_all = {
            "api-key": API_KEY,
            "format": "json",
            "filters[state]": "Gujarat",
            "limit": 3000
        }
        resp = requests.get(url, params=params_all, headers=headers, timeout=30, verify=False)
        if resp.status_code == 200:
            recs = resp.json().get("records", [])
            if recs:
                df_all = pd.DataFrame(recs)
                df_3 = df_all[df_all['district'].str.contains("Patan|Mahesana|Mehsana|Banas", case=False, na=False)]
                all_records.extend(df_3.to_dict('records'))
    except Exception:
        pass

    if len(all_records) < 5:
        for dist in ["Patan", "Mahesana", "Mehsana", "Banaskantha", "Banas Kantha"]:
            params = {
                "api-key": API_KEY,
                "format": "json",
                "filters[state]": "Gujarat",
                "filters[district]": dist,
                "limit": 500
            }
            try:
                resp = requests.get(url, params=params, headers=headers, timeout=20, verify=False)
                if resp.status_code == 200:
                    all_records.extend(resp.json().get("records", []))
            except Exception:
                pass

    if all_records:
        df = pd.DataFrame(all_records).drop_duplicates(
            subset=['district', 'market', 'commodity', 'arrival_date'], keep='first'
        )
        return df, True, "OK"

    return pd.DataFrame(), False, "સરકારી સર્વર હાલ વ્યસ્ત છે"

@st.cache_data
def load_crop_metadata():
    return pd.read_csv("apmc_data.csv")

df_crops = load_crop_metadata()

# હેડર
st.title("🌾 APMC લાઈવ બજાર ભાવ AI")
st.caption("પાટણ, મહેસાણા અને બનાસકાંઠાના માર્કેટ યાર્ડના સરકારી હરાજી ભાવ (પ્રતિ ૨૦ કિલો)")

with st.spinner("📡 ભારત સરકારના Agmarknet સર્વર પરથી લાઈવ હરાજી ભાવ લાવી રહ્યા છીએ..."):
    df_live, is_live, status_msg = fetch_live_apmc_data()

if is_live and not df_live.empty:
    latest_date = df_live['arrival_date'].iloc[0] if 'arrival_date' in df_live.columns else datetime.now().strftime('%d/%m/%Y')
    total_markets = df_live['market'].nunique()
    st.success(f"🟢 લાઈવ સરકારી સર્વર (Agmarknet) | હરાજી તારીખ: **{latest_date}** | કુલ **{total_markets} યાર્ડ** લાઈવ")
    
    patan_m = sorted(df_live[df_live['district'].str.contains("Patan", case=False, na=False)]['market'].dropna().unique().tolist())
    mehsana_m = sorted(df_live[df_live['district'].str.contains("Mahesana|Mehsana", case=False, na=False)]['market'].dropna().unique().tolist())
    bk_m = sorted(df_live[df_live['district'].str.contains("Banas", case=False, na=False)]['market'].dropna().unique().tolist())
    
    info_lines = ["📋 **આ જિલ્લાના આ APMC ના લાઈવ ડેટા નીચે મુજબ ઉપલબ્ધ છે:**"]
    info_lines.append(f"• **પાટણ જિલ્લો ({len(patan_m)}):** {', '.join(patan_m) if patan_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
    info_lines.append(f"• **મહેસાણા જિલ્લો ({len(mehsana_m)}):** {', '.join(mehsana_m) if mehsana_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
    info_lines.append(f"• **બનાસકાંઠા જિલ્લો ({len(bk_m)}):** {', '.join(bk_m) if bk_m else 'હાલ એન્ટ્રી ઉપલબ્ધ નથી'}")
    st.info("\n\n".join(info_lines))
else:
    st.warning("🟡 સરકારી Agmarknet સર્વર હાલ ધીમું હોવાથી પ્રમાણિત બેઝ ભાવ બતાવી રહ્યા છીએ (થોડીવાર પછી 'R' દબાવી લાઈવ ચેક કરો).")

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

# ૨. પાક પસંદ કરો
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

st.markdown(f"### 📊 **{crop_row['Crop_Gu']}** — {selected_dist_label} ના APMC ભાવ")

found_live_rows = []
if is_live and not df_live.empty:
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

st.subheader("૩. આજના હરાજી ભાવ (₹ પ્રતિ ૨૦ કિલો / ૧ મણ)")

if found_live_rows:
    live_table = pd.DataFrame(found_live_rows).drop_duplicates(subset=["માર્કેટ યાર્ડ (APMC)"])
    live_table = live_table.sort_values(by="ઊંચો ભાવ (₹)", ascending=False)
    st.dataframe(live_table, hide_index=True, use_container_width=True)
    top_row = live_table.iloc[0]
    avg_market_price = round(live_table["સરેરાશ ભાવ (₹)"].mean())
    st.success(f"🏆 **આજનું સૌથી ઊંચું બજાર:** {top_row['માર્કેટ યાર્ડ (APMC)']} ({top_row['જિલ્લો']}) — **₹{top_row['ઊંચો ભાવ (₹)']} / ૨૦ કિલો**")
else:
    patan_p = int(crop_row.get('Patan', crop_row.get('MSP_or_Base', 1000)))
    mehsana_p = int(crop_row.get('Unjha', crop_row.get('Mahesana', crop_row.get('Mehsana', patan_p))))
    bk_p = int(crop_row.get('Deesa', crop_row.get('Banaskantha', crop_row.get('BK', patan_p))))
    avg_market_price = patan_p
    
    fallback_data = [
        {"માર્કેટ યાર્ડ (APMC)": "પાટણ (બેઝ ભાવ)", "જિલ્લો": "Patan", "સરેરાશ ભાવ (₹)": patan_p},
        {"માર્કેટ યાર્ડ (APMC)": "ઊંઝા / મહેસાણા (બેઝ)", "જિલ્લો": "Mahesana", "સરેરાશ ભાવ (₹)": mehsana_p},
        {"માર્કેટ યાર્ડ (APMC)": "ડીસા / બનાસકાંઠા (બેઝ)", "જિલ્લો": "Banaskantha", "સરેરાશ ભાવ (₹)": bk_p}
    ]
    st.dataframe(pd.DataFrame(fallback_data), hide_index=True, use_container_width=True)
    st.info(f"ℹ️ **{selected_dist_label}** ના યાર્ડમાં આજે **{crop_row['Crop_Gu']}** ની લાઈવ એન્ટ્રી સર્વર પર ન હોવાથી પ્રમાણિત બેઝ ભાવ દર્શાવ્યા છે.")

# ૪. AI ભવિષ્યવાણી
st.subheader("૪. AI ભાવ ભવિષ્યવાણી અને ખેડૂત સલાહ")
X_train = np.array([[-20, -25, 15], [-10, -12, 8], [0, 0, 0], [10, 12, -5], [20, 25, -10]])
y_train = np.array([15.0, 8.0, 0.0, -6.0, -12.0])
model = LinearRegression().fit(X_train, y_train)

sowing_chg = float(crop_row.get('Sowing_Change_Pct', 0))
arrival_chg = float(crop_row.get('Arrival_Change_Pct', 0))
trend_3yr = float(crop_row.get('Trend_3Yr_Pct', 0))

features = np.array([[sowing_chg, arrival_chg, trend_3yr]])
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
    st.write(f"• **વાવેતરમાં ફેરફાર:** {sowing_chg}% (ગઈ સીઝનની સરખામણીએ)")
    st.write(f"• **યાર્ડમાં આવકનો ફેરફાર:** {arrival_chg}%")
    st.write(f"• **સરકારી ટેકાનો ભાવ (MSP / બેઝ):** ₹{crop_row.get('MSP_or_Base', avg_market_price)} પ્રતિ ૨૦ કિલો")
    st.info(f"📌 **નિષ્કર્ષ:** {crop_row.get('Evidence_Note', 'બજાર આવક અને વાવેતરના આધારે વિશ્લેષણ')}")
