import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from datetime import datetime
from io import BytesIO

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent

st.set_page_config(page_title="LIVE WEATHER PREDICTION", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #F0F7FF !important; }
section[data-testid="stSidebar"] { background-color: #0F172A !important; }
section[data-testid="stSidebar"] * { color: white !important; }
section[data-testid="stSidebar"] input { color: black !important; background: white !important; border-radius: 12px !important; }
section[data-testid="stSidebar"] button { background: #38BDF8 !important; color: white !important; border-radius: 20px !important; font-weight: 800 !important; border: none !important; }
h1 { color: #0F172A !important; font-weight: 900; font-size: 38px; text-align: center !important; }
.subtitle { color: #0284C7; font-weight: bold; letter-spacing: 2px; font-size: 13px; text-align: center; }
.agent-card { background: linear-gradient(135deg, #0284C7 0%, #38BDF8 60%, #7DD3FC 100%); border-radius: 24px; padding: 26px; color: white; box-shadow: 0 8px 20px rgba(2,132,199,0.3); }
.tool-card { background: white; border-radius: 20px; padding: 18px; text-align: center; box-shadow: 0 4px 12px rgba(2,132,199,0.12); border-top: 5px solid #38BDF8; }
.section-title { font-size: 22px; font-weight: 800; color: #0F172A; margin-top: 28px; margin-bottom: 12px; text-align: center; }
.chat-box { background: white; border-radius: 16px; padding: 16px; border-left: 6px solid #38BDF8; }
.manual-box { background: white; border-radius: 18px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); }
</style>
""", unsafe_allow_html=True)

@tool
def get_weather_tool(city: str) -> str:
    """Get live weather for a city."""
    try:
        geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10).json()
        if "results" not in geo: return f"City {city} not found."
        lat, lon = geo["results"][0]["latitude"], geo["results"][0]["longitude"]
        name = geo["results"][0]["name"]
        w = requests.get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_gusts_10m&timezone=auto", timeout=10).json()["current"]
        return f"Weather in {name}: Temp {w['temperature_2m']}C, Feels {w['apparent_temperature']}C, Humidity {w['relative_humidity_2m']}%, Wind {w['wind_speed_10m']} km/h, Gusts {w['wind_gusts_10m']} km/h, Cloud {w['cloud_cover']}%, Pressure {w['pressure_msl']} hPa, Rain {w['precipitation']}mm"
    except Exception as e:
        return f"Error: {e}"

@tool
def get_what_to_wear_tool(temp: float, rain: float, wind: float) -> str:
    """Tell what to wear based on temp, rain and wind."""
    if rain > 2: outfit = "Raincoat + Umbrella + Waterproof shoes."
    elif temp >= 35: outfit = "Light cotton T-shirt, shorts, sunglasses, cap, sunscreen. Drink lots of water."
    elif temp >= 25: outfit = "Light shirt / Kurti, comfortable pants, sandals."
    elif temp >= 15: outfit = "Full sleeves shirt + light jacket, jeans."
    elif temp >= 5: outfit = "Sweater + warm jacket, gloves, closed shoes."
    else: outfit = "Heavy jacket, muffler, gloves, warm cap, boots."
    if wind > 30: outfit += " Wind is strong, wear windproof jacket."
    return outfit

@tool
def get_travel_advice_tool(temp: float, wind: float, rain: float) -> str:
    """Give travel advice based on temp, wind and rain."""
    if rain > 5 or wind > 40: return "Not safe to travel. Heavy rain / strong wind. Stay indoors."
    elif rain > 1: return "Travel with umbrella. Roads may be slippery."
    elif temp > 38: return "Very hot. Avoid travel 12-4pm. Carry water bottle."
    elif temp < 5: return "Very cold. Wear warm clothes if travelling."
    else: return "Perfect weather for travel and outdoor activities!"

def get_coordinates(city_name):
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=en&format=json"
    r = requests.get(url, timeout=10).json()
    if "results" in r and len(r["results"]) > 0:
        d = r["results"][0]
        return d["latitude"], d["longitude"], d["name"], d.get("country", "")
    return None, None, None, None

def get_weather_full(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_gusts_10m&hourly=temperature_2m,precipitation_probability,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code&timezone=auto&forecast_days=7"
    return requests.get(url, timeout=10).json()

def weather_text(code):
    m = {0:"Sunny",1:"Mainly Clear",2:"Partly Cloudy",3:"Overcast",45:"Fog",51:"Light Drizzle",61:"Light Rain",63:"Rain",65:"Heavy Rain",71:"Light Snow",80:"Light Showers",81:"Showers",95:"Thunderstorm",96:"Thunderstorm + Hail",99:"Thunderstorm + Hail"}
    return m.get(code, "Unknown")
def weather_icon(code):
    if code in [0,1]: return "☀️"
    if code in [2]: return "⛅"
    if code in [3,45]: return "☁️"
    if code in [51,61,63,65,80,81]: return "🌧️"
    if code in [71]: return "❄️"
    if code in [95,96,99]: return "⛈️"
    return "🌤️"

# ---------- ATTRACTIVE PDF ----------
def make_beautiful_pdf(name, country, cur, daily, chat_history):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(2, 132, 199)
    pdf.rect(0, 0, 210, 42, 'F')
    pdf.set_y(8)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 22)
    pdf.cell(0, 10, "LIVE WEATHER PREDICTION", ln=True, align="C")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, "Live  |  Storm Prediction  |  News Report", ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, datetime.now().strftime("%A, %d %B %Y  |  %I:%M %p"), ln=True, align="C")
    pdf.ln(10)
    pdf.set_fill_color(224, 242, 254)
    pdf.rect(10, 48, 190, 22, 'F')
    pdf.set_xy(12, 50)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 8, f"{name}, {country}", ln=True)
    pdf.set_xy(12, 59)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"{weather_text(cur['weather_code'])}  |  Feels Like {cur['apparent_temperature']:.0f}C", ln=True)
    pdf.set_fill_color(2, 132, 199)
    pdf.rect(10, 74, 60, 28, 'F')
    pdf.set_xy(10, 78)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 28)
    pdf.cell(60, 12, f"{cur['temperature_2m']:.0f}C", align="C", ln=True)
    pdf.set_xy(10, 92)
    pdf.set_font("Arial", "", 9)
    pdf.cell(60, 6, "CURRENT TEMP", align="C", ln=True)
    pdf.set_text_color(15,23,42)
    pdf.set_xy(78, 76)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"Humidity: {cur['relative_humidity_2m']}%", ln=True)
    pdf.set_x(78)
    pdf.cell(0, 7, f"Wind: {cur['wind_speed_10m']} km/h  |  Gusts: {cur['wind_gusts_10m']} km/h", ln=True)
    pdf.set_x(78)
    pdf.cell(0, 7, f"Cloud: {cur['cloud_cover']}%  |  Pressure: {cur['pressure_msl']} hPa", ln=True)
    pdf.set_x(78)
    pdf.cell(0, 7, f"Rain: {cur['precipitation']} mm  |  High: {daily['temperature_2m_max'][0]:.0f}C  Low: {daily['temperature_2m_min'][0]:.0f}C", ln=True)
    pdf.ln(8)
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "   7-DAY FORECAST", ln=True, fill=True)
    pdf.set_text_color(15,23,42)
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(186, 230, 253)
    pdf.cell(40, 8, " Date", border=1, fill=True)
    pdf.cell(55, 8, " Condition", border=1, fill=True)
    pdf.cell(45, 8, " Max / Min", border=1, fill=True)
    pdf.cell(50, 8, " Rain (mm)", border=1, fill=True, ln=True)
    pdf.set_font("Arial", "", 10)
    for i in range(7):
        bg = (224,242,254) if i % 2 == 0 else (255,255,255)
        pdf.set_fill_color(*bg)
        pdf.cell(40, 8, f"  Day {i+1} - {daily['time'][i]}", border=1, fill=True)
        pdf.cell(55, 8, f"  {weather_text(daily['weather_code'][i])}", border=1, fill=True)
        pdf.cell(45, 8, f"  {daily['temperature_2m_max'][i]:.0f}C / {daily['temperature_2m_min'][i]:.0f}C", border=1, fill=True)
        pdf.cell(50, 8, f"  {daily['precipitation_sum'][i]} mm", border=1, fill=True, ln=True)
    pdf.ln(6)
    pdf.set_fill_color(240, 249, 255)
    pdf.rect(10, pdf.get_y(), 190, 28, 'F')
    pdf.set_font("Arial", "B", 11)
    pdf.set_xy(14, pdf.get_y()+2)
    pdf.cell(0, 7, "Deep Agent Advice:", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.set_x(14)
    wear = get_what_to_wear_tool.invoke({"temp": float(cur['temperature_2m']), "rain": float(cur['precipitation']), "wind": float(cur['wind_speed_10m'])})
    pdf.multi_cell(182, 6, f"{wear}")
    pdf.set_y(-20)
    pdf.set_font("Arial", "B", 11)
    pdf.set_text_color(2,132,199)
    pdf.cell(0, 10, "Made by Anum  |  LIVE WEATHER PREDICTION", align="C")
    return bytes(pdf.output())

# ---------- SIDEBAR - DARK ----------
with st.sidebar:
    st.markdown("## 🌦️ LIVE WEATHER PREDICTION")
    st.caption("Live • Storm Prediction • News Report")
    st.markdown("---")
    with st.form("search_form", clear_on_submit=False):
        city = st.text_input("Search City", value="Lahore", placeholder="Type city + press Enter")
        get_btn = st.form_submit_button("🔍 Search City")
    st.markdown("---")
    st.write("**About**")
    st.write("Check live weather, ask questions, and get travel + outfit advice for any city.")
    st.markdown("---")
    st.markdown("<p style='text-align:center; color:#38BDF8; font-weight:bold; font-size:16px;'>Made by Anum 💙</p>", unsafe_allow_html=True)

st.markdown("<h1>☀️ LIVE WEATHER PREDICTION</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>LIVE • STORM PREDICTION • NEWS REPORT</p>", unsafe_allow_html=True)

if "city_data" not in st.session_state: st.session_state.city_data = None
if "last_city" not in st.session_state: st.session_state.last_city = "Lahore"
if "chat" not in st.session_state: st.session_state.chat = []

city_changed = city.strip().lower() != st.session_state.last_city.strip().lower()
if get_btn or st.session_state.city_data is None or city_changed:
    lat, lon, name, country = get_coordinates(city)
    if lat is not None:
        st.session_state.city_data = (lat, lon, name, country, get_weather_full(lat, lon))
        st.session_state.last_city = city
    else:
        st.error("City not found.")

if st.session_state.city_data:
    lat, lon, name, country, data = st.session_state.city_data
    cur = data["current"]; daily = data["daily"]; hourly = data["hourly"]

    # 1. LAHORE BAR
    st.markdown(f"""
    <div class="agent-card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
                <div style="font-size:28px; font-weight:900;">📍 {name}, {country}</div>
                <div style="font-size:15px; margin-top:8px;">{weather_icon(cur['weather_code'])} {weather_text(cur['weather_code'])} • {cur['temperature_2m']:.0f}°C • Feels {cur['apparent_temperature']:.0f}°C</div>
                <div style="font-size:13px; margin-top:6px;">💧 {cur['relative_humidity_2m']}% Humidity • 💨 {cur['wind_speed_10m']} km/h Wind • ☁️ {cur['cloud_cover']}% Cloud • 🌧️ {cur['precipitation']}mm Rain</div>
            </div>
            <div style="text-align:center; background:white; color:#0F172A; border-radius:18px; padding:14px 18px;">
                <div style="font-size:36px; font-weight:900;">{cur['temperature_2m']:.0f}°</div>
                <div style="font-size:12px; font-weight:bold;">LIVE<br>WEATHER</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. ASK DEEP AGENT - RIGHT AFTER BAR
    st.markdown("<div class='section-title'>💬 Ask Deep Agent</div>", unsafe_allow_html=True)
    st.caption("Try: *What should I wear today?* / *Is it safe to travel?* / *Should I carry umbrella?*")
    with st.form("ask_form", clear_on_submit=False):
        q = st.text_input("Ask about this city", placeholder="e.g. What should I wear in Lahore today?")
        ask_btn = st.form_submit_button("🤖 Ask Deep Agent")
    if ask_btn and q.strip() != "":
        st.session_state.chat.append(("You", q))
        with st.spinner("🤖 Thinking... checking Weather + Wear + Travel..."):
            w = get_weather_tool.invoke({"city": name})
            wear = get_what_to_wear_tool.invoke({"temp": float(cur['temperature_2m']), "rain": float(cur['precipitation']), "wind": float(cur['wind_speed_10m'])})
            travel = get_travel_advice_tool.invoke({"temp": float(cur['temperature_2m']), "wind": float(cur['wind_speed_10m']), "rain": float(cur['precipitation'])})
            st.session_state.chat.append(("Deep Agent 🤖", f"**Weather:** {w}\n\n**👗 What To Wear:** {wear}\n\n**✈️ Travel:** {travel}"))
        st.rerun()
    for who, msg in st.session_state.chat:
        if who == "You":
            st.markdown(f"<div style='text-align:right; background:#BAE6FD; border-radius:12px; padding:10px 14px; margin:6px 0;'><b>You:</b> {msg}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='chat-box'><b>{who}:</b><br>{msg}</div>", unsafe_allow_html=True)

    # 3. 7-DAY
    st.markdown("<div class='section-title'>📅 7-Day Forecast</div>", unsafe_allow_html=True)
    d_cols = st.columns(7)
    for i in range(7):
        dc = daily["weather_code"][i]
        with d_cols[i]:
            st.markdown(f"<div class='tool-card'><b>Day {i+1}</b><br>{weather_icon(dc)}<br><small>{weather_text(dc)}</small><br><b>{daily['temperature_2m_max'][i]:.0f}° / {daily['temperature_2m_min'][i]:.0f}°</b><br>💧 {daily['precipitation_sum'][i]}mm</div>", unsafe_allow_html=True)

    # 4. MANUAL PREDICTION
    st.markdown("<div class='section-title'>🧪 Manual Prediction</div>", unsafe_allow_html=True)
    st.markdown("<div class='manual-box'>", unsafe_allow_html=True)
    mc1, mc2, mc3, mc4 = st.columns(4)
    with mc1: m_temp = st.slider("Temperature (°C)", -10.0, 50.0, 28.0)
    with mc2: m_humidity = st.slider("Humidity (%)", 0, 100, 65)
    with mc3: m_wind = st.slider("Wind (km/h)", 0, 120, 10)
    with mc4: m_rain = st.slider("Rain (mm)", 0.0, 20.0, 0.0)
    manual_btn = st.button("🔮 Predict From My Values")
    if manual_btn:
        wear_m = get_what_to_wear_tool.invoke({"temp": float(m_temp), "rain": float(m_rain), "wind": float(m_wind)})
        st.info(f"**Temp {m_temp}°C, Humidity {m_humidity}%, Wind {m_wind} km/h, Rain {m_rain}mm** | 👗 {wear_m}")
    st.markdown("</div>", unsafe_allow_html=True)

    # 5. GRAPH - BEFORE REPORT
    st.markdown("<div class='section-title'>📈 Temperature - Next 24 Hours</div>", unsafe_allow_html=True)
    df_h = pd.DataFrame({"Time": [h[11:16] for h in hourly["time"][:24]], "Temp": hourly["temperature_2m"][:24]})
    fig = px.area(df_h, x="Time", y="Temp", color_discrete_sequence=["#0284C7"])
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="#F0F7FF", height=300)
    st.plotly_chart(fig, use_container_width=True)

    # 6. WEATHER REPORT - AT THE END - SINGLE CLICK DOWNLOAD
    st.markdown("<div class='section-title'>📰 Weather Report</div>", unsafe_allow_html=True)
    st.write("Click below to download your beautiful report:")
    pdf_bytes = make_beautiful_pdf(name, country, cur, daily, st.session_state.chat)
    st.download_button("⬇️ Download Report (PDF)", data=pdf_bytes, file_name=f"{name}_Weather_Report.pdf", mime="application/pdf")