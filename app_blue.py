import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from datetime import datetime
from io import BytesIO
import re
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent

st.set_page_config(page_title="LIVE WEATHER PREDICTION", layout="wide")

# ---------- NEW STYLE - MOVING CLOUDS + SKY STYLE FOR ANUM ----------
st.markdown("""
<style>
.stApp { background: linear-gradient(180deg, #BFDBFE 0%, #E0F2FE 30%, #FFFFFF 100%) !important; }
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0B1D51 0%, #1E3A8A 100%) !important; }
section[data-testid="stSidebar"] * { color: white !important; }
section[data-testid="stSidebar"] input { color: black !important; background: white !important; border-radius: 12px !important; }
section[data-testid="stSidebar"] button { background: linear-gradient(90deg, #2563EB, #38BDF8) !important; color: white !important; border-radius: 20px !important; font-weight: 800 !important; border: none !important; width: 100%; }

@keyframes cloudMove1 { 0% { left: -80px; } 100% { left: 110%; } }
@keyframes cloudMove2 { 0% { left: -120px; } 100% { left: 110%; } }
@keyframes cloudMove3 { 0% { left: -60px; } 100% { left: 110%; } }
@keyframes floatSun { 0%,100% { transform: translateY(0px) rotate(0deg); } 50% { transform: translateY(-8px) rotate(8deg); } }
@keyframes bounce { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }

.top-nav { background: white; border-radius: 18px; padding: 12px 18px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 6px 20px rgba(11,29,81,0.08); border: 1px solid #DBEAFE; margin-bottom: 12px; }
.top-nav b { color: #0B1D51; font-size: 18px; }
.top-nav span { background: #DCFCE7; color: #166534; padding: 5px 12px; border-radius: 20px; font-size: 12px; font-weight: 800; }
.main-title { font-size: 46px; font-weight: 900; color: #0B1D51; line-height: 0.95; }
.main-title span { color: #0284C7; }
.main-sub { color: #475569; font-size: 14px; margin-top: 6px; }

/* LAHORE BAR WITH MOVING CLOUDS */
.hero-sky { background: linear-gradient(135deg, #38BDF8 0%, #60A5FA 40%, #1D4ED8 100%); border-radius: 28px; padding: 0px; color: white; box-shadow: 0 16px 35px rgba(29,78,216,0.35); overflow: hidden; position: relative; margin-top: 14px; }
.cloud { position: absolute; font-size: 42px; opacity: 0.95; z-index: 1; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.15)); }
.cloud1 { top: 8px; animation: cloudMove1 18s linear infinite; }
.cloud2 { top: 52px; font-size: 30px; opacity: 0.8; animation: cloudMove2 26s linear infinite; animation-delay: 2s; }
.cloud3 { top: 22px; font-size: 54px; opacity: 0.9; animation: cloudMove3 32s linear infinite; animation-delay: 6s; }
.cloud4 { top: 95px; font-size: 26px; opacity: 0.7; animation: cloudMove1 22s linear infinite; animation-delay: 10s; }
.hero-content { position: relative; z-index: 2; padding: 24px 24px 18px 24px; }
.hero-city { font-size: 32px; font-weight: 900; text-shadow: 0 2px 8px rgba(0,0,0,0.25); }
.hero-cond { font-size: 15px; opacity: 0.95; margin-top: 2px; font-weight: 600; }
.hero-temp { font-size: 76px; font-weight: 900; line-height: 1; text-shadow: 0 4px 12px rgba(0,0,0,0.25); }
.hero-icon-big { font-size: 68px; background: rgba(255,255,255,0.25); width: 96px; height: 96px; border-radius: 50%; display: flex; align-items: center; justify-content: center; border: 2px solid rgba(255,255,255,0.5); animation: floatSun 3s ease-in-out infinite; }
.mini-stat { background: rgba(255,255,255,0.22); backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,0.35); border-radius: 16px; padding: 10px; text-align: center; }
.mini-stat b { font-size: 17px; }
.mini-stat div { font-size: 12px; opacity: 0.95; }
.section-title { font-size: 22px; font-weight: 900; color: #0B1D51; margin-top: 26px; margin-bottom: 12px; }
.section-title span { color: #0284C7; }
.tool-card { background: white; border-radius: 20px; padding: 16px 8px; text-align: center; box-shadow: 0 8px 20px rgba(11,29,81,0.07); border: 1px solid #E0E7FF; animation: bounce 4s ease-in-out infinite; }
.chat-box { background: white; border-radius: 18px; padding: 16px 18px; border: 1px solid #BFDBFE; border-left: 6px solid #0284C7; }
.ask-box { background: white; border-radius: 24px; padding: 20px; box-shadow: 0 10px 25px rgba(11,29,81,0.07); border: 1px solid #DBEAFE; }
.manual-box { background: white; border-radius: 24px; padding: 20px; box-shadow: 0 8px 20px rgba(0,0,0,0.05); border: 1.5px dashed #0284C7; }
.report-box { background: linear-gradient(135deg, #0B1D51, #0284C7); border-radius: 24px; padding: 24px; color: white; text-align: center; }
.stButton>button { border-radius: 20px !important; background: #0284C7 !important; color: white !important; font-weight: 800 !important; border: none !important; }
.stDownloadButton>button { background: white !important; color: #0B1D51 !important; font-weight: 900 !important; border-radius: 20px !important; }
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

def predict_storm(temp, humidity, wind, pressure, precip, cloud, code):
    score = 0
    if wind >= 40: score += 30
    elif wind >= 25: score += 15
    if precip >= 5: score += 25
    elif precip >= 1: score += 12
    if cloud >= 85: score += 15
    elif cloud >= 70: score += 8
    if humidity >= 85: score += 10
    if pressure < 1000: score += 15
    elif pressure < 1010: score += 7
    if code in [95,96,99]: score += 30
    elif code in [65,82]: score += 20
    elif code in [63,81]: score += 10
    score = min(score, 100)
    if score >= 70: level, advice = "HIGH STORM RISK", "Stay indoors. Avoid travel. Secure windows."
    elif score >= 45: level, advice = "MODERATE STORM RISK", "Carry umbrella. Avoid open areas."
    elif score >= 25: level, advice = "LOW RISK - Rain Possible", "Light rain possible. Safe with precautions."
    else: level, advice = "NO STORM - SAFE - Weather Clear", "Weather is safe. Good for outdoor activities."
    return score, level, advice

# ---------- UNIVERSAL AGENT - WHATEVER YOU WRITE, IT WILL ANSWER ----------
def extract_city_from_question(question, current_city):
    q = question.lower().strip()
    m = re.search(r'\bin\s+([a-z]+(?:\s+[a-z]+)?)(?:\s*\?|\s*\.|\s*$|\s+today|\s+tomorrow|\s+please)', q)
    if m:
        city = m.group(1).strip().title()
        parts = city.split()
        if len(parts) > 2:
            city = " ".join(parts[-2:])
        if len(city) > 2:
            return city
    known = ["murree","naran","lahore","karachi","islamabad","rawalpindi","peshawar","quetta","hyderabad","multan","faisalabad","hunza","swat","kalam","skardu","gilgit","abbottabad","mansehra","kashmir","muree","murri","dubai","london","paris","new york","tokyo","delhi","mumbai","toronto","sydney","berlin","istanbul","bangkok","singapore","mecca","madina","riyadh","jeddah","kaghan","shogran","babusar","neelum","australia","canada","america","england"]
    for c in known:
        if c in q:
            if c in ["muree","murri"]: return "Murree"
            return c.title()
    words = re.findall(r'[a-z]+', q)
    stop = {"what","is","the","weather","in","for","at","of","today","tomorrow","should","i","wear","will","it","rain","is","it","safe","to","travel","storm","wind","humidity","how","hot","cold","tell","me","about","please","can","going","visit","trip","clothes","dress","umbrella","carry","there","any","chance","snowfall","snow","hi","hello","hey","salam","assalam","batao","kya","hai","aaj","kal"}
    for w in words:
        if w not in stop and len(w) > 2:
            return w.title()
    return current_city

def get_smart_agent_answer(question, current_name, current_country, current_data):
    ql = question.lower()
    if ql.strip() in ["hi","hello","hey","salam","assalam o alaikum","aoa","hi mia","hello mia"]:
        return f"👋 Hi Anum! I am your Weather Agent 💙 Ask me anything like:\n- *What is weather in Dubai?*\n- *What should I wear in Karachi?*\n- *Will it rain in Murree?*\n- *Is there snowfall in Murree?*\n\nRight now in **{current_name}**: {weather_text(current_data['current']['weather_code'])}, {current_data['current']['temperature_2m']:.0f}°C"
    target_city = extract_city_from_question(question, current_name)
    use_name, use_country, use_cur, use_data = current_name, current_country, current_data["current"], current_data
    note = ""
    if target_city.lower() != current_name.lower():
        lat2, lon2, name2, country2 = get_coordinates(target_city)
        if lat2 is not None:
            try:
                data2 = get_weather_full(lat2, lon2)
                use_name, use_country, use_cur, use_data = name2, country2, data2["current"], data2
            except:
                pass
        else:
            note = f"⚠️ I could not find '{target_city}' exactly, so I am showing you weather for **{current_name}** (your current city). Try correct spelling like Murree, Dubai, Karachi.\n\n"
    temp = float(use_cur["temperature_2m"])
    rain = float(use_cur["precipitation"])
    wind = float(use_cur["wind_speed_10m"])
    humidity = use_cur["relative_humidity_2m"]
    cloud = use_cur["cloud_cover"]
    pressure = use_cur["pressure_msl"]
    code = use_cur["weather_code"]
    score, level, advice = predict_storm(temp, humidity, wind, pressure, rain, cloud, code)
    wear = get_what_to_wear_tool.invoke({"temp": temp, "rain": rain, "wind": wind})
    travel = get_travel_advice_tool.invoke({"temp": temp, "wind": wind, "rain": rain})
    rain_chance = use_data["hourly"]["precipitation_probability"][0] if use_data["hourly"].get("precipitation_probability") else 0
    cond = weather_text(code)
    header = f"{note}📍 **{use_name}, {use_country}** — {cond}, {temp:.0f}°C (Feels {use_cur['apparent_temperature']:.0f}°C) | Humidity {humidity}% | Wind {wind} km/h | Rain {rain}mm | Rain Chance {rain_chance}%"
    if any(w in ql for w in ["snow", "barf"]):
        snow_days = []
        for i in range(7):
            code_d = use_data["daily"]["weather_code"][i]
            min_t = use_data["daily"]["temperature_2m_min"][i]
            if code_d in [71,73,75] or min_t <= 1:
                snow_days.append(f"Day {i+1} ({use_data['daily']['time'][i]}): Min {min_t:.0f}°C - Snow Possible ❄️")
        if snow_days:
            snow_ans = f"YES! Snowfall chance in {use_name} ❄️\n" + "\n".join(snow_days)
        else:
            snow_ans = f"No snowfall in {use_name} in next 7 days. Min temp {min(use_data['daily']['temperature_2m_min']):.0f}°C - too warm for snow. Current {temp:.0f}°C, {cond}."
        return f"{header}\n\n❄️ **Snowfall in {use_name}:** {snow_ans}\n\n👗 {wear}\n\n✈️ {travel}"
    elif any(w in ql for w in ["wear", "cloth", "dress", "outfit", "pehn", "kapre"]):
        return f"{header}\n\n👗 **What To Wear in {use_name}:** {wear}\n\n💡 Temp {temp:.0f}°C, Rain {rain}mm, Wind {wind} km/h."
    elif any(w in ql for w in ["travel", "safe", "trip", "journey", "go to", "visit", "outing", "jana"]):
        return f"{header}\n\n✈️ **Travel in {use_name}:** {travel}\n\n⛈️ Storm: {level} - {score}% | {advice}"
    elif any(w in ql for w in ["rain", "barish", "umbrella", "wet"]):
        ans = "Yes, rain expected. Carry umbrella ☔" if (rain_chance >= 50 or rain > 1) else ("Light rain possible. Keep umbrella." if rain_chance >= 20 else "No rain. No need umbrella.")
        return f"{header}\n\n🌧️ **Rain in {use_name}:** {ans} (Chance {rain_chance}%)\n\n👗 {wear}"
    elif any(w in ql for w in ["storm", "thunder", "toofan"]):
        return f"{header}\n\n⛈️ **Storm in {use_name}:** {score}% - {level}\n{advice}"
    elif any(w in ql for w in ["wind", "hawa"]):
        return f"{header}\n\n💨 **Wind in {use_name}:** {wind} km/h, Gusts {use_cur['wind_gusts_10m']} km/h.\n\n✈️ {travel}"
    elif any(w in ql for w in ["humidity", "hot", "cold", "temperature", "temp", "garmi", "sardi"]):
        return f"{header}\n\n🌡️ **Temp in {use_name}:** {temp:.0f}°C, Feels {use_cur['apparent_temperature']:.0f}°C, Max {use_data['daily']['temperature_2m_max'][0]:.0f}°C / Min {use_data['daily']['temperature_2m_min'][0]:.0f}°C.\n\n👗 {wear}"
    elif any(w in ql for w in ["weather", "mosam", "forecast"]):
        return f"{header}\n\n🌤️ **Full Weather in {use_name}:** {cond}. Max {use_data['daily']['temperature_2m_max'][0]:.0f}°C / Min {use_data['daily']['temperature_2m_min'][0]:.0f}°C. Storm {score}% - {level}.\n\n👗 {wear}\n\n✈️ {travel}"
    else:
        return f"{header}\n\n🌤️ **Weather in {use_name}:** {cond}. Storm {score}% - {level}. {advice}\n\n👗 **Wear:** {wear}\n\n✈️ **Travel:** {travel}\n\n💡 Tip: Try - *What should I wear in Karachi? / Will it rain in Murree? / Snowfall in Naran?*"

def make_beautiful_pdf(name, country, cur, daily):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(11, 29, 81)
    pdf.rect(0, 0, 210, 42, 'F')
    pdf.set_fill_color(56, 189, 248)
    pdf.rect(0, 42, 210, 4, 'F')
    pdf.set_y(8)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 22)
    pdf.cell(0, 10, "LIVE WEATHER PREDICTION", ln=True, align="C")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, "Live  |  Storm Prediction  |  News Report", ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, datetime.now().strftime("%A, %d %B %Y  |  %I:%M %p"), ln=True, align="C")
    pdf.ln(10)
    pdf.set_fill_color(239, 246, 255)
    pdf.rect(10, 48, 190, 22, 'F')
    pdf.set_xy(12, 50)
    pdf.set_text_color(11, 29, 81)
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 8, f"{name}, {country}", ln=True)
    pdf.set_xy(12, 59)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"{weather_text(cur['weather_code'])}  |  Feels Like {cur['apparent_temperature']:.0f}C", ln=True)
    pdf.set_fill_color(29, 78, 216)
    pdf.rect(10, 74, 60, 28, 'F')
    pdf.set_xy(10, 78)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 28)
    pdf.cell(60, 12, f"{cur['temperature_2m']:.0f}C", align="C", ln=True)
    pdf.set_xy(10, 92)
    pdf.set_font("Arial", "", 9)
    pdf.cell(60, 6, "CURRENT TEMP", align="C", ln=True)
    pdf.set_text_color(11,29,81)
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
    pdf.set_fill_color(11, 29, 81)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "   7-DAY FORECAST", ln=True, fill=True)
    pdf.set_text_color(11,29,81)
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(191, 219, 254)
    pdf.cell(40, 8, " Date", border=1, fill=True)
    pdf.cell(55, 8, " Condition", border=1, fill=True)
    pdf.cell(45, 8, " Max / Min", border=1, fill=True)
    pdf.cell(50, 8, " Rain (mm)", border=1, fill=True, ln=True)
    pdf.set_font("Arial", "", 10)
    for i in range(7):
        bg = (239, 246, 255) if i % 2 == 0 else (255,255,255)
        pdf.set_fill_color(*bg)
        pdf.cell(40, 8, f"  Day {i+1} - {daily['time'][i]}", border=1, fill=True)
        pdf.cell(55, 8, f"  {weather_text(daily['weather_code'][i])}", border=1, fill=True)
        pdf.cell(45, 8, f"  {daily['temperature_2m_max'][i]:.0f}C / {daily['temperature_2m_min'][i]:.0f}C", border=1, fill=True)
        pdf.cell(50, 8, f"  {daily['precipitation_sum'][i]} mm", border=1, fill=True, ln=True)
    pdf.ln(6)
    pdf.set_fill_color(239, 246, 255)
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
    pdf.set_text_color(56,189,248)
    pdf.cell(0, 10, "Made by Anum  |  LIVE WEATHER PREDICTION", align="C")
    return bytes(pdf.output())

with st.sidebar:
    st.markdown("## 🌦️ LIVE WEATHER PREDICTION")
    st.caption("Live • Storm Prediction • News Report")
    st.markdown("---")
    with st.form("search_form", clear_on_submit=False):
        city = st.text_input("🔍 Search City", value="Lahore", placeholder="Type city + press Enter")
        get_btn = st.form_submit_button("Search City")
    st.markdown("---")
    st.write("**About**")
    st.write("Check live weather, ask questions, and get travel + outfit advice for any city.")
    st.markdown("---")
    st.markdown("<p style='text-align:center; color:#38BDF8; font-weight:bold; font-size:16px;'>Made by Anum 💙</p>", unsafe_allow_html=True)

st.markdown("""<div class="top-nav"><div><b>🌦️ LIVE WEATHER</b> <span style="background:#EFF6FF; color:#1D4ED8; font-weight:700;">PREDICTION</span></div><div><span>● LIVE NOW</span></div></div>""", unsafe_allow_html=True)
st.markdown("<div class='main-title'>Live Weather<br><span>Prediction ☀️</span></div>", unsafe_allow_html=True)
st.markdown("<div class='main-sub'>Check live weather for any city • Ask Deep Agent anything • Get travel + outfit advice instantly</div>", unsafe_allow_html=True)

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
        st.error("City not found. Try: Lahore, Karachi, Dubai, London, New York")

if st.session_state.city_data:
    lat, lon, name, country, data = st.session_state.city_data
    cur = data["current"]; daily = data["daily"]; hourly = data["hourly"]
    # LAHORE BAR WITH MOVING CLOUDS - THIS IS THE NEW PART
    st.markdown(f"""
    <div class="hero-sky">
        <div class="cloud cloud1">☁️</div>
        <div class="cloud cloud2">☁️</div>
        <div class="cloud cloud3">☁️</div>
        <div class="cloud cloud4">☁️</div>
        <div class="hero-content">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div>
                    <div style="font-size:12px; letter-spacing:1.5px; font-weight:800; opacity:0.95;">📍 {datetime.now().strftime('%A, %d %B %Y')} • LIVE • PAKISTAN</div>
                    <div class="hero-city">📍 {name}, {country}</div>
                    <div class="hero-cond">{weather_text(cur['weather_code'])} • Feels like {cur['apparent_temperature']:.0f}°C • Max {daily['temperature_2m_max'][0]:.0f}° / Min {daily['temperature_2m_min'][0]:.0f}°</div>
                    <div style="display:flex; gap:10px; margin-top:14px; align-items:center;">
                        <div class="hero-temp">{cur['temperature_2m']:.0f}°</div>
                        <div style="background:white; color:#1D4ED8; padding:6px 14px; border-radius:20px; font-weight:800; font-size:12px;">● LIVE WEATHER</div>
                    </div>
                </div>
                <div class="hero-icon-big">{weather_icon(cur['weather_code'])}</div>
            </div>
            <div style="display:grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap:10px; margin-top:16px;">
                <div class="mini-stat"><div>💧 Humidity</div><b>{cur['relative_humidity_2m']}%</b></div>
                <div class="mini-stat"><div>💨 Wind</div><b>{cur['wind_speed_10m']} km/h</b></div>
                <div class="mini-stat"><div>☁️ Cloud</div><b>{cur['cloud_cover']}%</b></div>
                <div class="mini-stat"><div>🌧️ Rain</div><b>{cur['precipitation']} mm</b></div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div class='section-title'>💬 <span>Ask</span> Deep Agent</div>", unsafe_allow_html=True)
    st.markdown("<div class='ask-box'>", unsafe_allow_html=True)
    st.caption("Try: What is weather in Dubai? / What should I wear in Karachi? / Will it rain in Murree? / Is there snowfall in Murree?")
    with st.form("ask_form", clear_on_submit=True):
        q = st.text_input("Ask about any city + any question", placeholder="e.g. What should I wear in Karachi today?")
        ask_btn = st.form_submit_button("🤖 Ask Deep Agent")
    if ask_btn and q.strip() != "":
        st.session_state.chat.append(("You", q))
        with st.spinner("🤖 Thinking... fetching live weather for your city..."):
            ans = get_smart_agent_answer(q, name, country, data)
            st.session_state.chat.append(("Deep Agent 🤖", ans))
        st.rerun()
    for who, msg in st.session_state.chat:
        if who == "You":
            st.markdown(f"<div style='text-align:right; background:#DBEAFE; border-radius:12px; padding:10px 14px; margin:6px 0;'><b>You:</b> {msg}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='chat-box'><b>{who}:</b><br>{msg}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-title'>📅 <span>7-Day</span> Forecast</div>", unsafe_allow_html=True)
    d_cols = st.columns(7)
    for i in range(7):
        dc = daily["weather_code"][i]
        with d_cols[i]:
            st.markdown(f"<div class='tool-card'><b>Day {i+1}</b><br><span style='font-size:26px;'>{weather_icon(dc)}</span><br><small>{weather_text(dc)}</small><br><b>{daily['temperature_2m_max'][i]:.0f}° / {daily['temperature_2m_min'][i]:.0f}°</b><br>💧 {daily['precipitation_sum'][i]}mm</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-title'>🧪 <span>Manual</span> Prediction</div>", unsafe_allow_html=True)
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

    st.markdown("<div class='section-title'>📈 <span>Temperature</span> - Next 24 Hours</div>", unsafe_allow_html=True)
    df_h = pd.DataFrame({"Time": [h[11:16] for h in hourly["time"][:24]], "Temp": hourly["temperature_2m"][:24]})
    fig = px.area(df_h, x="Time", y="Temp", color_discrete_sequence=["#0284C7"])
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="#E0F2FE", height=300)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("<div class='section-title'>📰 <span>Weather</span> Report</div>", unsafe_allow_html=True)
    st.markdown("<div class='report-box'>", unsafe_allow_html=True)
    st.write("Your beautiful report is ready - click below to download:")
    pdf_bytes = make_beautiful_pdf(name, country, cur, daily)
    st.download_button("⬇️ Download Report (PDF)", data=pdf_bytes, file_name=f"{name}_Weather_Report.pdf", mime="application/pdf")
    st.markdown("</div>", unsafe_allow_html=True)