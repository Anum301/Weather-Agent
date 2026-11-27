# app.py - FINAL - Anum Weather - No Personal Name
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="Anum Weather", page_icon="🌤️", layout="wide")

st.markdown("""
<style>
.stApp{ background: linear-gradient(180deg,#fdf2ff 0%,#eef4ff 50%,#ffffff 100%); }
h1,h2,h3{ color:#1e1b4b !important; }
.hero{
 background: linear-gradient(135deg,#a855f7 0%,#ec4899 50%,#3b82f6 100%);
 color:white !important; border-radius:28px; padding:28px;
 box-shadow:0 15px 40px rgba(168,85,247,.35);
}
.hero h1{ color:white !important; font-size:65px !important; margin:0 !important; line-height:1.1; }
.hero h2{ color:white !important; margin:0 !important; font-size:30px; }
.hero p{ color:white !important; opacity:.9; margin:4px 0 !important; }
.glass{
 background:rgba(255,255,255,.85);
 border-radius:20px; padding:20px; text-align:center;
 box-shadow:0 8px 25px rgba(0,0,0,.06); border:1px solid #fff;
}
.glass h2{ color:#7c3aed !important; margin:0; font-size:32px; }
.day-card{
 background:white; border-radius:18px; padding:16px 8px; text-align:center;
 box-shadow:0 6px 20px rgba(0,0,0,.05);
}
.stButton>button{ border-radius:30px !important; background:linear-gradient(90deg,#a855f7,#ec4899) !important; color:white !important; border:none !important; font-weight:700 !important; padding:10px 22px !important; }
div[data-testid="stDownloadButton"]>button{ background:linear-gradient(90deg,#22c55e,#16a34a) !important; border-radius:30px !important; color:white !important; font-weight:700 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='text-align:center'>🌤️ Anum Weather Studio</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#7c3aed;font-weight:600'>Live Weather • Storm Prediction • News Report PDF</p>", unsafe_allow_html=True)

def get_coords(city):
    r = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10)
    d = r.json()
    if not d.get("results"): return None
    p = d["results"][0]
    return p["latitude"], p["longitude"], p["name"], p.get("country","")

def get_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_gusts_10m&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max&timezone=auto&forecast_days=7"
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
    c.setFillColorRGB(0.66, 0.33, 0.97); c.rect(0, h-70, w, 70, fill=1, stroke=0)
    c.setFillColorRGB(1,1,1); c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w/2, h-35, "Weather Analysis & Storm Prediction Report")
    c.setFont("Helvetica", 10)
    c.drawCentredString(w/2, h-55, f"City: {city_full} | {datetime.now().strftime('%d %b %Y %I:%M %p')}")
    cur = data["current"]
    y = h-110
    c.setFillColorRGB(0,0,0); c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "1. Live Weather Update"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Temperature: {cur['temperature_2m']} C | Feels Like: {cur['apparent_temperature']} C", f"Condition: {code_text(cur['weather_code'])}", f"Humidity: {cur['relative_humidity_2m']}% | Wind: {cur['wind_speed_10m']} km/h", f"Pressure: {cur['pressure_msl']} hPa"]:
        c.drawString(20*mm, y, ln); y-=16
    y-=10; c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "2. Storm Prediction"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Risk Score: {score}/100 - {level}", f"Max Rain: {max_rain}% at {rain_time}", f"Max Wind: {max_wind} km/h"]:
        c.drawString(20*mm, y, ln); y-=16
    y-=10; c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "3. 7-Day Forecast"); y-=18
    c.setFont("Helvetica", 11)
    for i in range(7):
        c.drawString(20*mm, y, f"{data['daily']['time'][i]}: {code_text(data['daily']['weather_code'][i])} - {data['daily']['temperature_2m_max'][i]}C / {data['daily']['temperature_2m_min'][i]}C - Rain {data['daily']['precipitation_probability_max'][i]}%")
        y-=16
    c.showPage(); c.save(); buf.seek(0); return buf.getvalue()

# SIDEBAR - NO AGENT, NO NAME
with st.sidebar:
    st.markdown("### 🔍 Search")
    city_in = st.text_input("City", "Lahore")
    st.button("Check Weather 🚀", type="primary")

loc = get_coords(city_in)
if not loc:
    st.error("City nahi mili, dobara try karo!")
    st.stop()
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
elif score>=40: level="MODERATE RISK - Rain Likely"
elif score>=20: level="LOW RISK"
else: level="NO STORM - SAFE"
rain_time = data["hourly"]["time"][rain_probs.index(max_rain)]

# HERO
with st.container():
    st.markdown('<div class="hero">', unsafe_allow_html=True)
    colL, colR = st.columns([2,1])
    with colL:
        st.markdown(f"<h2>📍 {name}, {country}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p>{datetime.now().strftime('%A, %d %B %Y')}</p>", unsafe_allow_html=True)
        st.markdown(f"<p>{code_emoji(cur['weather_code'])} {code_text(cur['weather_code'])}</p>", unsafe_allow_html=True)
    with colR:
        st.markdown(f"<h1 style='text-align:right'>{round(cur['temperature_2m'])}°C</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:right'>Feels like {round(cur['apparent_temperature'])}°C</p>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:right'>H: {round(data['daily']['temperature_2m_max'][0])}° L: {round(data['daily']['temperature_2m_min'][0])}°</p>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# LAST UPDATED LINE - WITHOUT NAME
st.caption(f"🕒 Last Updated: {datetime.now().strftime('%I:%M %p')} • Source: Open-Meteo • Location: {name}, {country}")

st.markdown("<br>", unsafe_allow_html=True)

if score<40:
    st.success(f"✅ {level}")
else:
    st.error(f"🚨 {level} • Rain {max_rain}% around {rain_time}")

st.subheader("✨ Today's Factors")
f1,f2,f3,f4 = st.columns(4)
with f1: st.markdown(f"<div class='glass'><div style='font-size:32px'>💧</div><h2>{cur['relative_humidity_2m']}%</h2><b>Humidity</b></div>", unsafe_allow_html=True)
with f2: st.markdown(f"<div class='glass'><div style='font-size:32px'>💨</div><h2>{round(cur['wind_speed_10m'])} km/h</h2><b>Wind</b></div>", unsafe_allow_html=True)
with f3: st.markdown(f"<div class='glass'><div style='font-size:32px'>🌡️</div><h2>{round(cur['pressure_msl'])}</h2><b>Pressure</b></div>", unsafe_allow_html=True)
with f4: st.markdown(f"<div class='glass'><div style='font-size:32px'>☀️</div><h2>{data['hourly']['uv_index'][datetime.now().hour]:.1f}</h2><b>UV Index</b></div>", unsafe_allow_html=True)

st.subheader("📅 7-Day Forecast")
cols = st.columns(7)
for i, col in enumerate(cols):
    dt = datetime.strptime(data['daily']['time'][i], "%Y-%m-%d")
    label = "Today" if i==0 else ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][dt.weekday()]
    with col:
        st.markdown(f"<div class='day-card'><b>{label}</b><br><span style='font-size:30px'>{code_emoji(data['daily']['weather_code'][i])}</span><br><b>{round(data['daily']['temperature_2m_max'][i])}° / {round(data['daily']['temperature_2m_min'][i])}°</b><br><small>💧 {data['daily']['precipitation_probability_max'][i]}%</small></div>", unsafe_allow_html=True)

st.subheader("📈 Temperature Trend — Next 24 Hours")
df = pd.DataFrame({"Time": pd.to_datetime(data["hourly"]["time"][:24]), "Temperature": data["hourly"]["temperature_2m"][:24]})
fig = px.area(df, x="Time", y="Temperature", color_discrete_sequence=["#a855f7"])
fig.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
st.plotly_chart(fig, use_container_width=True)

st.subheader("📰 Download for News Feed")
pdf_bytes = make_pdf(city_full, data, level, min(score,100), max_rain, rain_time, max_wind)
st.download_button("📄 Get Weather Report (PDF)", data=pdf_bytes, file_name=f"Weather_{name}.pdf", mime="application/pdf", type="primary")
