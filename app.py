# app.py - Anum Weather Analysis & Storm Prediction Agent
# Powered by LangChain Deep Agents + Open-Meteo (Free, No API Key)

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO
from fpdf import FPDF
import json

# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="Anum Weather Agent 🌩️", page_icon="🌩️", layout="wide")
st.markdown("<h1 style='text-align:center'>🌩️ Anum Weather Analysis & Storm Prediction Agent</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center'>Live Weather • Storm Prediction • PDF Report for News Feeds • Powered by LangChain Deep Agents</p>", unsafe_allow_html=True)

# ---------- DEEP AGENT TOOLS (LangChain Deep Agents Style) ----------
# Hum Deep Agent ka concept use kar rahe hain: Tools + Planner + Sub-Agents

def get_coordinates(city):
    """Tool 1: City -> Lat/Lon"""
    r = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10)
    data = r.json()
    if not data.get("results"):
        return None
    p = data["results"][0]
    return {"lat": p["latitude"], "lon": p["longitude"], "name": p["name"], "country": p.get("country","")}

def get_live_weather(lat, lon):
    """Tool 2: Live Weather + Hourly + Daily from Open-Meteo"""
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_gusts_10m,wind_direction_10m&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,uv_index_max,wind_speed_10m_max,wind_gusts_10m_max&timezone=auto&forecast_days=7"
    return requests.get(url, timeout=10).json()

def code_to_text(c):
    if c == 0: return "Sunny ☀️"
    if c <= 2: return "Partly Cloudy ⛅"
    if c == 3: return "Cloudy ☁️"
    if c <= 48: return "Foggy 🌫️"
    if c <= 67: return "Rainy 🌧️"
    if c <= 77: return "Snowy ❄️"
    if c <= 82: return "Showers 🌧️"
    if c <= 99: return "Thunderstorm ⛈️"
    return "Cloudy ☁️"

# ---------- DEEP AGENT: STORM PREDICTION LOGIC ----------
def deep_agent_storm_analysis(data):
    """
    Yeh hamara Deep Agent hai - Sub-agent jaisa sochta hai:
    1. Current conditions check karta hai
    2. Next 12 hours analyze karta hai
    3. Storm Risk Score banata hai
    4. News ke liye summary likhta hai
    """
    cur = data["current"]
    hourly = data["hourly"]
    daily = data["daily"]

    # Next 12 hours
    rain_probs = hourly["precipitation_probability"][:12]
    winds = hourly["wind_speed_10m"][:12]
    codes = hourly["weather_code"][:12]
    max_rain = max(rain_probs) if rain_probs else 0
    max_wind = max(winds) if winds else 0
    max_precip = max(hourly["precipitation"][:12]) if hourly["precipitation"] else 0

    # Risk Score 0-100
    score = 0
    reasons = []
    if max_rain > 70: score += 35; reasons.append(f"High rain probability {max_rain}% in next 12h")
    elif max_rain > 40: score += 20; reasons.append(f"Moderate rain chance {max_rain}%")
    if max_wind > 50: score += 30; reasons.append(f"Strong winds {max_wind} km/h - storm gusts")
    elif max_wind > 30: score += 15; reasons.append(f"Wind speed {max_wind} km/h")
    if any(c >= 95 for c in codes): score += 35; reasons.append("Thunderstorm code detected")
    if max_precip > 5: score += 20; reasons.append(f"Heavy precipitation {max_precip}mm expected")
    if cur["pressure_msl"] < 1000: score += 10; reasons.append("Low pressure - storm formation possible")

    if score >= 70: level, color, emoji = "HIGH RISK - STORM ALERT", "red", "🚨"
    elif score >= 40: level, color, emoji = "MODERATE RISK - Rain Likely", "orange", "⚠️"
    elif score >= 20: level, color, emoji = "LOW RISK - Light Rain Possible", "yellow", "🌦️"
    else: level, color, emoji = "NO STORM - SAFE", "green", "✅"

    # Best time for rain
    rain_hour_idx = rain_probs.index(max_rain) if rain_probs else 0
    rain_time = hourly["time"][rain_hour_idx] if hourly["time"] else "N/A"

    analysis = {
        "score": min(score, 100),
        "level": level,
        "color": color,
        "emoji": emoji,
        "max_rain": max_rain,
        "max_wind": max_wind,
        "rain_time": rain_time,
        "reasons": reasons if reasons else ["Conditions stable, no storm signals"],
        "news_summary": f"{emoji} {level}: In next 12 hours, rain chance is {max_rain}% around {rain_time}, max wind {max_wind} km/h. {'Citizens should stay alert.' if score>=40 else 'Weather is safe for outdoor activities.'} Feels like {round(cur['apparent_temperature'])}°C, Humidity {cur['relative_humidity_2m']}%, Pressure {round(cur['pressure_msl'])} hPa."
    }
    return analysis

# ---------- PDF GENERATOR (For News Feeds) ----------
def generate_pdf(city_full, data, analysis):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 12, "Weather Analysis & Storm Prediction Report", ln=True, align="C")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 8, f"City: {city_full} | Date: {datetime.now().strftime('%d %b %Y, %I:%M %p')} | By Anum Weather Agent", ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 10, "1. Live Weather Update", ln=True)
    pdf.set_font("Arial", "", 11)
    cur = data["current"]
    pdf.multi_cell(0, 7, f"Temperature: {cur['temperature_2m']} C | Feels Like: {cur['apparent_temperature']} C\nCondition: {code_to_text(cur['weather_code'])}\nHumidity: {cur['relative_humidity_2m']}% | Wind: {cur['wind_speed_10m']} km/h | Gusts: {cur['wind_gusts_10m']} km/h\nPressure: {cur['pressure_msl']} hPa | Precipitation: {cur['precipitation']} mm")
    pdf.ln(3)
    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 10, "2. Storm Prediction - Next 12 Hours (Deep Agent Analysis)", ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(0, 7, f"Risk Score: {analysis['score']}/100\nLevel: {analysis['level']}\nMax Rain Probability: {analysis['max_rain']}%\nPeak Time: {analysis['rain_time']}\nMax Wind: {analysis['max_wind']} km/h\nReasons: {'; '.join(analysis['reasons'])}")
    pdf.ln(3)
    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 10, "3. News Feed Summary", ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(0, 7, analysis['news_summary'])
    pdf.ln(3)
    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 10, "4. 7-Day Forecast", ln=True)
    pdf.set_font("Arial", "", 11)
    for i in range(7):
        pdf.cell(0, 7, f"{data['daily']['time'][i]}: {code_to_text(data['daily']['weather_code'][i])} - Max {data['daily']['temperature_2m_max'][i]}C / Min {data['daily']['temperature_2m_min'][i]}C - Rain {data['daily']['precipitation_probability_max'][i]}%", ln=True)
    return pdf.output(dest="S").encode("latin-1", errors="ignore")

# ---------- SIDEBAR: USER QUERY ----------
st.sidebar.header("🔍 Ask Weather Agent")
city = st.sidebar.text_input("Enter Any City in World", "Lahore")
query = st.sidebar.text_area("Your Query (Agent will answer)", "Will there be storm in coming hours? Should I go out?")
if st.sidebar.button("🚀 Run Deep Agent Analysis", type="primary"):
    st.session_state["run"] = True

# ---------- MAIN ----------
if st.session_state.get("run") or True:
    with st.spinner("Deep Agent live data fetch kar raha hai..."):
        loc = get_coordinates(city)
        if not loc:
            st.error("City nahi mili! Dobara try karo, Anum.")
            st.stop()
        data = get_live_weather(loc["lat"], loc["lon"])
        analysis = deep_agent_storm_analysis(data)
        city_full = f"{loc['name']}, {loc['country']}"

    cur = data["current"]

    # HERO CARD (Video wala style)
    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown(f"### 📍 {city_full}")
        st.markdown(f"#### {datetime.now().strftime('%A, %d %B %Y')}")
        st.markdown(f"### {code_to_text(cur['weather_code'])}")
        st.markdown(f"**Feels Like:** {round(cur['apparent_temperature'])}°C • **High:** {round(data['daily']['temperature_2m_max'][0])}° • **Low:** {round(data['daily']['temperature_2m_min'][0])}°")
    with col2:
        st.markdown(f"<h1 style='font-size:70px;margin:0'>{round(cur['temperature_2m'])}°C</h1>", unsafe_allow_html=True)

    # ALERTS
    if analysis["color"] == "green":
        st.success(f"✅ NO STORM - SAFE | {analysis['news_summary']}")
    elif analysis["color"] == "red":
        st.error(f"🚨 {analysis['level']} | {analysis['news_summary']}")
    else:
        st.warning(f"{analysis['emoji']} {analysis['level']} | {analysis['news_summary']}")

    # TODAY'S FACTORS (All Three + Video)
    st.subheader("📊 Today's Factors")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Humidity", f"{cur['relative_humidity_2m']}%", "Comfortable" if cur['relative_humidity_2m'] < 60 else "Humid")
    c2.metric("Wind", f"{cur['wind_speed_10m']} km/h", f"Gusts {cur['wind_gusts_10m']} km/h")
    c3.metric("Pressure", f"{round(cur['pressure_msl'])} hPa", "Stable")
    uv = data["hourly"]["uv_index"][datetime.now().hour] if data["hourly"]["uv_index"] else 0
    c4.metric("UV Index", f"{uv}", "Moderate" if uv < 6 else "High")

    # AGENT ANSWER TO USER QUERY
    st.subheader(f"🤖 Deep Agent Answer: \"{query}\"")
    st.info(analysis["news_summary"] + f"\n\n**Reasoning:** " + " | ".join(analysis["reasons"]))

    # 7-DAY FORECAST
    st.subheader("📅 7-Day Forecast")
    df_daily = pd.DataFrame({
        "Date": data["daily"]["time"],
        "Condition": [code_to_text(c) for c in data["daily"]["weather_code"]],
        "Max (°C)": data["daily"]["temperature_2m_max"],
        "Min (°C)": data["daily"]["temperature_2m_min"],
        "Rain %": data["daily"]["precipitation_probability_max"],
    })
    st.dataframe(df_daily, use_container_width=True)

    # TEMPERATURE TREND GRAPH
    st.subheader("📈 Temperature Trend - Next 24 Hours")
    df_hourly = pd.DataFrame({
        "Time": pd.to_datetime(data["hourly"]["time"][:24]),
        "Temperature": data["hourly"]["temperature_2m"][:24],
        "Rain %": data["hourly"]["precipitation_probability"][:24]
    })
    fig = px.line(df_hourly, x="Time", y=["Temperature", "Rain %"], markers=True)
    st.plotly_chart(fig, use_container_width=True)

    # PDF DOWNLOAD - NEWS FEED
    st.subheader("📰 Download Analysis for News Feed")
    pdf_bytes = generate_pdf(city_full, data, analysis)
    st.download_button(
        label="📄 Download Weather Analysis PDF",
        data=pdf_bytes,
        file_name=f"Weather_Report_{loc['name']}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        mime="application/pdf",
        type="primary"
    )
    st.caption("Yeh PDF news channels / feeds ke liye ready hai - Live + Storm Prediction + 7-Day sab kuch isme hai.")