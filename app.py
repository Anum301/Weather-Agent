# app.py - ATTRACTIVE VERSION - Navy + Gold - For Anum
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="Anum Weather", page_icon="🌤️", layout="wide")

# ---------- NEW ATTRACTIVE THEME ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');
* { font-family: 'Poppins', sans-serif !important; }

/* FIX 2 - FRONT PAGE: No gradient background anymore. Solid light color, so text never disappears on scroll */
.stApp{ background:#fff7ed; }
h1,h2,h3{ color:#0f172a !important; }

/* TOP TITLE - FIX 2: Dark text on light background, so it stays readable */
.top-title{ text-align:center; color:#0f172a !important; font-size:42px !important; font-weight:800 !important; margin:0 !important; letter-spacing:-1px; }
.top-sub{ text-align:center; color:#d97706 !important; font-weight:600; font-size:14px; letter-spacing:3px; }

/* HERO - GLASS PREMIUM */
.hero{
 background: linear-gradient(135deg,#0ea5e9 0%,#6366f1 50%,#f59e0b 100%);
 border-radius:32px; padding:32px; color:white;
 box-shadow: 0 20px 50px rgba(99,102,241,.45);
 border:1px solid rgba(255,255,255,.3);
}
.hero h1{ color:white !important; font-size:90px !important; margin:0 !important; line-height:1; font-weight:800 !important; }
.hero h2{ color:white !important; margin:0 !important; font-size:32px; font-weight:700; }
.hero p{ color:white !important; margin:5px 0 !important; opacity:.95; }
.pill{ background:rgba(255,255,255,.22); padding:8px 16px; border-radius:50px; display:inline-block; font-weight:700; font-size:14px; backdrop-filter:blur(10px); }

/* WHITE CARDS - FLOATING */
.white-card{
 background:white; border-radius:24px; padding:22px; text-align:center;
 box-shadow:0 10px 30px rgba(0,0,0,.08);
}
.white-card h2{ color:#0f172a !important; font-size:34px; margin:5px 0 !important; font-weight:800; }
.white-card b{ color:#0f172a; }
.white-card small{ color:#94a3b8; }

/* HOURLY */
.hour-card{
 background: linear-gradient(180deg,#ffffff,#fef3c7);
 border-radius:20px; padding:16px 6px; text-align:center;
 box-shadow:0 8px 20px rgba(0,0,0,.06); border:1px solid #fde68a;
}
.hour-card b{ color:#0f172a; }

/* DAY CARD */
.day-card{
 background:white; border-radius:22px; padding:16px 8px; text-align:center;
 box-shadow:0 8px 22px rgba(0,0,0,.06); border-top:4px solid #f59e0b;
}
.day-card:hover{ transform:translateY(-5px); transition:.2s; box-shadow:0 15px 30px rgba(0,0,0,.12); }

/* BUTTONS */
.stButton>button{ background:#f59e0b !important; color:#0f172a !important; border-radius:50px !important; font-weight:800 !important; border:none !important; padding:12px 24px !important; box-shadow:0 8px 20px rgba(245,158,11,.4) !important; }
div[data-testid="stDownloadButton"]>button{ background:linear-gradient(90deg,#0ea5e9,#6366f1) !important; color:white !important; border-radius:50px !important; font-weight:800 !important; border:none !important; }

/* FIX 1 - SIDEBAR: Do NOT force white on everything. Only labels are white. Input text stays black on white box. */
section[data-testid="stSidebar"]{ background:#0f172a !important; }
section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span{ color:white !important; }
section[data-testid="stSidebar"] input{ background:white !important; color:#0f172a !important; }
section[data-testid="stSidebar"] input::placeholder{ color:#94a3b8 !important; }
</style>
""", unsafe_allow_html=True)

# TOP
st.markdown("<p class='top-title'>🌤️ ANUM WEATHER</p>", unsafe_allow_html=True)
st.markdown("<p class='top-sub'>LIVE • STORM PREDICTION • NEWS REPORT</p>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

def get_coords(city):
    r = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10)
    d = r.json()
    if not d.get("results"): return None
    p = d["results"][0]
    return p["latitude"], p["longitude"], p["name"], p.get("country","")

def get_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_gusts_10m&hourly=temperature_2m,precipitation_probability,weather_code,wind_speed_10m,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max&timezone=auto&forecast_days=7"
    return requests.get(url, timeout=10).json()

def code_text(c):
    if c==0: return "Sunny"
    if c<=2: return "Partly Cloudy"
    if c==3: return "Cloudy"
    if c<=48: return "Foggy"
    if c<=67: return "Rainy"
    if c<=77: return "Snowy"
    return "Thunderstorm"
def code_emoji(c):
    if c==0: return "☀️"
    if c<=2: return "⛅"
    if c==3: return "☁️"
    if c<=48: return "🌫️"
    if c<=67: return "🌧️"
    if c<=77: return "❄️"
    return "⛈️"

def make_pdf(city_full, data, level, score, max_rain, rain_time, max_wind):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColorRGB(0.06, 0.09, 0.16); c.rect(0, h-70, w, 70, fill=1, stroke=0)
    c.setFillColorRGB(0.96, 0.62, 0.04); c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w/2, h-35, "ANUM WEATHER - STORM REPORT")
    c.setFillColorRGB(1,1,1); c.setFont("Helvetica", 10)
    c.drawCentredString(w/2, h-55, f"City: {city_full} | {datetime.now().strftime('%d %b %Y %I:%M %p')}")
    cur = data["current"]; y = h-110
    c.setFillColorRGB(0,0,0); c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "1. Live Weather"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Temperature: {cur['temperature_2m']} C | Feels Like: {cur['apparent_temperature']} C", f"Condition: {code_text(cur['weather_code'])}", f"Humidity: {cur['relative_humidity_2m']}% | Wind: {cur['wind_speed_10m']} km/h", f"Pressure: {cur['pressure_msl']} hPa"]:
        c.drawString(20*mm, y, ln); y-=16
    y-=8; c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "2. Storm Prediction"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Risk: {score}/100 - {level}", f"Max Rain: {max_rain}% at {rain_time}", f"Max Wind: {max_wind} km/h"]:
        c.drawString(20*mm, y, ln); y-=16
    c.showPage(); c.save(); buf.seek(0); return buf.getvalue()

# SIDEBAR - DARK
with st.sidebar:
    st.markdown("### 🌍 Search City")
    city_in = st.text_input("City name", "Lahore")
    st.markdown("**Quick Cities**")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Lahore"): city_in = "Lahore"
        if st.button("Karachi"): city_in = "Karachi"
    with c2:
        if st.button("Islamabad"): city_in = "Islamabad"
        if st.button("London"): city_in = "London"
    st.markdown("<br>", unsafe_allow_html=True)
    st.button("Check Weather →", type="primary")

loc = get_coords(city_in)
if not loc:
    st.error("City not found!"); st.stop()
lat, lon, name, country = loc
data = get_weather(lat, lon)
cur = data["current"]
city_full = f"{name}, {country}"

rain_probs = data["hourly"]["precipitation_probability"][:12]
winds = data["hourly"]["wind_speed_10m"][:12]
codes = data["hourly"]["weather_code"][:12]
max_rain = max(rain_probs); max_wind = max(winds)
score=0
if max_rain>70: score+=35
elif max_rain>40: score+=20
if max_wind>50: score+=30
if any(c>=95 for c in codes): score+=35
if cur["pressure_msl"]<1000: score+=10
if score>=70: level="HIGH RISK - STORM ALERT"
elif score>=40: level="MODERATE RISK"
elif score>=20: level="LOW RISK"
else: level="NO STORM - SAFE"
rain_time = data["hourly"]["time"][rain_probs.index(max_rain)]

# HERO - ONE SINGLE BLOCK, NO SPLIT
st.markdown(f"""
<div class="hero" style="display:flex; justify-content:space-between; align-items:flex-start; gap:20px;">
  <div style="flex:1;">
    <h2>📍 {name}, {country}</h2>
    <p>{datetime.now().strftime('%A • %d %B %Y')}</p>
    <div style="margin-top:14px;"><span class="pill">{code_emoji(cur['weather_code'])} {code_text(cur['weather_code'])}</span> &nbsp; <span class="pill">🌅 {data['daily']['sunrise'][0][11:]} • 🌇 {data['daily']['sunset'][0][11:]}</span></div>
    <p style="margin-top:16px !important; font-size:15px;">💧 Humidity {cur['relative_humidity_2m']}% &nbsp; • &nbsp; 💨 Wind {round(cur['wind_speed_10m'])} km/h &nbsp; • &nbsp; 🌞 UV {data['daily']['uv_index_max'][0]}</p>
  </div>
  <div style="text-align:right; flex-shrink:0;">
    <h1>{round(cur['temperature_2m'])}°</h1>
    <p style="font-weight:700;">Feels {round(cur['apparent_temperature'])}°C</p>
    <p>H {round(data['daily']['temperature_2m_max'][0])}° &nbsp; L {round(data['daily']['temperature_2m_min'][0])}°</p>
  </div>
</div>
""", unsafe_allow_html=True)

st.caption(f"🕒 Last Updated: {datetime.now().strftime('%I:%M %p')} • Source: Open-Meteo • Location: {name}, {country}")
st.markdown("<br>", unsafe_allow_html=True)

# STORM ALERT
if score<40:
    st.success(f"✅ {level} — Weather is Clear")
else:
    st.error(f"🚨 {level} • Rain {max_rain}% around {rain_time} • Wind {max_wind} km/h")

# HOURLY
st.subheader("⏰ Hourly Forecast")
hcols = st.columns(6)
for i, col in enumerate(hcols):
    t = data["hourly"]["time"][i][11:16]
    with col:
        st.markdown(f"<div class='hour-card'><b>{t}</b><br><span style='font-size:28px'>{code_emoji(data['hourly']['weather_code'][i])}</span><br><b style='font-size:18px'>{round(data['hourly']['temperature_2m'][i])}°C</b><br><small>💧 {data['hourly']['precipitation_probability'][i]}%</small></div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# HIGHLIGHTS
st.subheader("✨ Today's Highlights")
f1,f2,f3,f4 = st.columns(4)
with f1: st.markdown(f"<div class='white-card'><div style='font-size:34px'>💧</div><h2>{cur['relative_humidity_2m']}%</h2><b>Humidity</b><br><small>Comfortable</small></div>", unsafe_allow_html=True)
with f2: st.markdown(f"<div class='white-card'><div style='font-size:34px'>💨</div><h2>{round(cur['wind_speed_10m'])} <span style='font-size:16px'>km/h</span></h2><b>Wind</b><br><small>Gusts {cur['wind_gusts_10m']} km/h</small></div>", unsafe_allow_html=True)
with f3: st.markdown(f"<div class='white-card'><div style='font-size:34px'>🧭</div><h2>{round(cur['pressure_msl'])}</h2><b>Pressure</b><br><small>hPa • Stable</small></div>", unsafe_allow_html=True)
with f4: st.markdown(f"<div class='white-card'><div style='font-size:34px'>☀️</div><h2>{data['daily']['uv_index_max'][0]}</h2><b>UV Index</b><br><small>Use Sunscreen</small></div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# 7 DAY
st.subheader("📅 7-Day Forecast")
cols = st.columns(7)
for i, col in enumerate(cols):
    dt = datetime.strptime(data['daily']['time'][i], "%Y-%m-%d")
    label = "Today" if i==0 else ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][dt.weekday()]
    with col:
        st.markdown(f"<div class='day-card'><b>{label}</b><br><span style='font-size:32px'>{code_emoji(data['daily']['weather_code'][i])}</span><br><b>{round(data['daily']['temperature_2m_max'][i])}° / {round(data['daily']['temperature_2m_min'][i])}°</b><br><small>💧 {data['daily']['precipitation_probability_max'][i]}%</small></div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# GRAPH
st.subheader("📊 Temperature — Next 24 Hours")
df = pd.DataFrame({"Time": pd.to_datetime(data["hourly"]["time"][:24]), "Temp": data["hourly"]["temperature_2m"][:24]})
fig = px.area(df, x="Time", y="Temp", color_discrete_sequence=["#6366f1"])
fig.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
fig.update_traces(fill="tozeroy", line=dict(width=3))
st.plotly_chart(fig, use_container_width=True)

st.subheader("📰 News Report")
pdf_bytes = make_pdf(city_full, data, level, min(score,100), max_rain, rain_time, max_wind)
st.download_button("📄 Download Weather Report (PDF)", data=pdf_bytes, file_name=f"Weather_{name}.pdf", mime="application/pdf", type="primary")
