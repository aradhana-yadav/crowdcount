

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import glob
import time

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI Crowd Command Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

CSV_FILE = "crowd_analytics.csv"
ALERT_FOLDER = "alerts"
LIVE_FRAME = "live_frame.jpg"

# =====================================================
# 2. PROFESSIONAL THEME
# =====================================================

st.markdown("""
<style>
.stApp {
    background-color: #0b1120;
    color: #e2e8f0;
}

[data-testid="stHeader"] {
    background-color: #0b1120;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

section[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #263248;
}

section[data-testid="stSidebar"] h2 {
    color: #f1f5f9;
}

h1, h2, h3, h4 {
    color: #f1f5f9 !important;
}

p, label {
    color: #cbd5e1;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #19263b, #151e30);
    border: 1px solid #293951;
    border-radius: 14px;
    padding: 20px;
    min-height: 120px;
}

[data-testid="stMetricLabel"] {
    color: #94a3b8 !important;
}

[data-testid="stMetricValue"] {
    color: #38bdf8 !important;
    font-weight: 800;
}

.stButton > button,
.stDownloadButton > button {
    background-color: #1e3a5f;
    color: white;
    border: 1px solid #365779;
    border-radius: 9px;
    font-weight: 600;
    min-height: 42px;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background-color: #2563a5;
    color: white;
    border-color: #38bdf8;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
}

.stTabs [aria-selected="true"] {
    color: #38bdf8 !important;
}

hr {
    border-color: #293951;
}

[data-testid="stImage"] img {
    border-radius: 12px;
}

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. SIDEBAR CONTROL PANEL
# =====================================================

with st.sidebar:

    st.title("🛡️ AI COMMAND")

    st.caption("SMART CROWD MONITORING SYSTEM")

    st.divider()

    st.subheader("⚙️ System Controls")

    max_limit = st.slider(
        "🚨 Overcrowding Threshold",
        min_value=1,
        max_value=50,
        value=5
    )

    auto_refresh = st.toggle(
        "⚡ Real-Time Auto Refresh",
        value=True
    )

    st.caption("Refresh interval: 1 second")

    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()

    st.divider()

    st.subheader("📊 Data Management")

    if os.path.exists(CSV_FILE):

        with open(CSV_FILE, "rb") as file:

            st.download_button(
                "📥 Download Analytics CSV",
                data=file,
                file_name="crowd_report.csv",
                mime="text/csv",
                use_container_width=True
            )

    else:
        st.info("Analytics file not available.")

    st.divider()

    st.subheader("🖥️ System Information")

    st.success("● Monitoring Enabled")

    st.caption("AI Computer Vision Surveillance")
    st.caption("YOLO Detection & Tracking")


# =====================================================
# 4. DASHBOARD HEADER
# =====================================================

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.title("🛡️ AI-Powered Smart Crowd Command Center")

    st.caption(
        "Real-Time Computer Vision Surveillance | "
        "Crowd Density | Heatmap Analytics | Automated Alerts"
    )

with header_col2:

    st.success("● SYSTEM LIVE")

st.divider()


# =====================================================
# 5. LOAD AND VALIDATE DATA
# =====================================================

if not os.path.exists(CSV_FILE):

    st.warning(
        "Waiting for crowd_analytics.csv. "
        "Please run your main camera detection script first."
    )

    st.stop()

try:

    df = pd.read_csv(CSV_FILE)

except Exception as e:

    st.error(f"Error reading CSV: {e}")
    st.stop()


if df.empty:

    st.info("⏳ Initializing AI data stream...")
    st.stop()


required_columns = [
    "Timestamp",
    "Total_Live_People",
    "Entry_Count",
    "Exit_Count",
    "Max_Dwell_Sec"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:

    st.error(f"Missing CSV columns: {missing_columns}")
    st.stop()


latest = df.iloc[-1]

live_count = int(latest["Total_Live_People"])
entries = int(latest["Entry_Count"])
exits = int(latest["Exit_Count"])
dwell = int(latest["Max_Dwell_Sec"])


# Dwell Time Formatting

m, s = divmod(dwell, 60)
h, m = divmod(m, 60)

if h > 0:
    dwell_str = f"{h}h {m}m {s}s"
elif m > 0:
    dwell_str = f"{m}m {s}s"
else:
    dwell_str = f"{s}s"


# =====================================================
# 6. CROWD STATUS
# =====================================================

st.subheader("🚨 Crowd Safety Status")

if live_count > max_limit:

    st.error(
        f"CRITICAL OVERCROWDING ALERT! "
        f"Current crowd count: {live_count}. "
        f"Safe limit: {max_limit} people."
    )

else:

    st.success(
        f"AREA SAFE & NORMAL — "
        f"Crowd density is within the safe threshold "
        f"({live_count}/{max_limit})."
    )


# =====================================================
# 7. LIVE MONITORING KPI CARDS
# =====================================================

st.subheader("📊 Live Monitoring Overview")

k1, k2, k3, k4 = st.columns(4)

with k1:

    st.metric(
        label="👥 Live Crowd Count",
        value=live_count,
        delta="Overcrowded" if live_count > max_limit else "Safe"
    )

with k2:

    st.metric(
        label="🟢 Total Inward Entries",
        value=entries
    )

with k3:

    st.metric(
        label="🔴 Total Outward Exits",
        value=exits
    )

with k4:

    st.metric(
        label="⏱️ Maximum Dwell Time",
        value=dwell_str
    )


st.divider()


# =====================================================
# 8. LIVE CAMERA FEED
# =====================================================

vid_col, gauge_col = st.columns([1.35, 1])

with vid_col:

    st.subheader("🎥 Live AI Camera & Heatmap Feed")

    with st.container(border=True):

        if os.path.exists(LIVE_FRAME):

            st.image(
                LIVE_FRAME,
                use_container_width=True
            )

            st.caption(
                "AI-powered real-time person detection and tracking"
            )

        else:

            st.info(
                "Waiting for live video frame. "
                "Ensure cv2.imwrite('live_frame.jpg', frame) "
                "is active in your main script."
            )


# =====================================================
# 9. CROWD CAPACITY METER
# =====================================================

with gauge_col:

    st.subheader("🧭 Crowd Capacity Meter")

    with st.container(border=True):

        gauge_max = max(max_limit * 2, 10)

        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=live_count,

                number={
                    "font": {
                        "size": 40,
                        "color": "#f1f5f9"
                    }
                },

                delta={
                    "reference": max_limit,
                    "increasing": {"color": "#ef4444"},
                    "decreasing": {"color": "#22c55e"}
                },

                gauge={
                    "axis": {
                        "range": [0, gauge_max],
                        "tickcolor": "#94a3b8"
                    },

                    "bar": {
                        "color": (
                            "#ef4444"
                            if live_count > max_limit
                            else "#38bdf8"
                        )
                    },

                    "bgcolor": "#19263b",
                    "borderwidth": 0,

                    "steps": [
                        {
                            "range": [0, max_limit * 0.7],
                            "color": "rgba(34,197,94,0.20)"
                        },
                        {
                            "range": [
                                max_limit * 0.7,
                                max_limit
                            ],
                            "color": "rgba(234,179,8,0.20)"
                        },
                        {
                            "range": [max_limit, gauge_max],
                            "color": "rgba(239,68,68,0.20)"
                        }
                    ],

                    "threshold": {
                        "line": {
                            "color": "#ef4444",
                            "width": 4
                        },
                        "thickness": 0.8,
                        "value": max_limit
                    }
                }
            )
        )

        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font={"color": "#e2e8f0"},
            height=270,
            margin=dict(l=20, r=20, t=25, b=10)
        )

        st.plotly_chart(
            fig_gauge,
            use_container_width=True,
            config={"displayModeBar": False}
        )


# =====================================================
# 10. ACTIVE ZONE OCCUPANCY
# =====================================================

zone_raw = str(
    latest.get("Active_Zone_Metrics", "")
)

if ":" in zone_raw:

    st.subheader("📍 Active Zone Occupancy")

    zone_data = []

    for item in zone_raw.split(";"):

        if ":" in item:

            try:

                z_name, z_val = item.strip().split(":", 1)

                zone_data.append({
                    "Zone": z_name.strip(),
                    "People": int(z_val.strip())
                })

            except ValueError:
                continue

    if zone_data:

        z_df = pd.DataFrame(zone_data)

        fig_zone = px.bar(
            z_df,
            x="Zone",
            y="People",
            color="Zone",
            text_auto=True,
            color_discrete_sequence=[
                "#38bdf8",
                "#818cf8",
                "#a78bfa",
                "#2dd4bf"
            ]
        )

        fig_zone.update_traces(
            textposition="outside",
            textfont=dict(color="white")
        )

        fig_zone.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font={"color": "#e2e8f0"},
            height=280,
            margin=dict(l=15, r=15, t=20, b=15),
            showlegend=False,
            xaxis=dict(showgrid=False),
            yaxis=dict(gridcolor="#293951")
        )

        st.plotly_chart(
            fig_zone,
            use_container_width=True,
            config={"displayModeBar": False}
        )


st.divider()


# =====================================================
# 11. ADVANCED ANALYTICS TABS
# =====================================================

st.subheader("📈 Advanced Analytics & Monitoring")

tab1, tab2, tab3 = st.tabs([
    "📈 Traffic & Flow Analytics",
    "🚨 Alert Snapshots Gallery",
    "📄 System Data Logs"
])


# =====================================================
# TAB 1: TRAFFIC ANALYTICS
# =====================================================

with tab1:

    c1, c2 = st.columns(2)

    recent_df = df.tail(15).copy()

    recent_df["Short_Time"] = pd.to_datetime(
        recent_df["Timestamp"],
        errors="coerce"
    ).dt.strftime("%H:%M:%S")

    recent_df = recent_df.dropna(
        subset=["Short_Time"]
    )

    with c1:

        st.markdown("### 📊 Crowd Density Trend")

        fig_trend = px.area(
            recent_df,
            x="Short_Time",
            y="Total_Live_People",
            markers=True,
            color_discrete_sequence=["#38bdf8"]
        )

        fig_trend.add_hline(
            y=max_limit,
            line_dash="dash",
            line_color="#ef4444",
            annotation_text="Safe Limit",
            annotation_font_color="#ef4444"
        )

        fig_trend.update_layout(
            title="Live Crowd Count",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0"),
            title_font=dict(color="#38bdf8", size=17),
            height=350,
            xaxis=dict(
                title="Time",
                showgrid=False
            ),
            yaxis=dict(
                title="Number of People",
                gridcolor="#293951"
            )
        )

        st.plotly_chart(
            fig_trend,
            use_container_width=True,
            config={"displayModeBar": False}
        )

    with c2:

        st.markdown("### 🚪 Crowd Movement Analysis")

        summary_df = pd.DataFrame({
            "Movement Type": [
                "Inward Entries",
                "Outward Exits",
                "Currently Inside"
            ],

            "Count": [
                entries,
                exits,
                live_count
            ]
        })

        fig_bar = px.bar(
            summary_df,
            x="Movement Type",
            y="Count",
            text="Count",
            color="Movement Type",

            color_discrete_map={
                "Inward Entries": "#4ade80",
                "Outward Exits": "#fb923c",
                "Currently Inside": "#38bdf8"
            }
        )

        fig_bar.update_traces(
            textposition="outside",
            textfont=dict(color="white", size=14)
        )

        fig_bar.update_layout(
            title="Inward vs Outward Movement",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0"),
            title_font=dict(color="#38bdf8", size=17),
            showlegend=False,
            height=350,
            xaxis=dict(
                title="",
                showgrid=False
            ),
            yaxis=dict(
                title="Total People",
                gridcolor="#293951",
                range=[
                    0,
                    max(entries, exits, live_count) + 5
                ]
            )
        )

        st.plotly_chart(
            fig_bar,
            use_container_width=True,
            config={"displayModeBar": False}
        )


# =====================================================
# TAB 2: ALERT SNAPSHOTS GALLERY
# =====================================================

with tab2:

    st.markdown("### 🚨 Captured Overcrowding Events")

    alert_images = sorted(
        glob.glob(
            os.path.join(ALERT_FOLDER, "*.jpg")
        ),
        reverse=True
    )

    if alert_images:

        st.caption(
            f"Total captured alert snapshots: {len(alert_images)}"
        )

        cols = st.columns(4)

        for idx, img_path in enumerate(alert_images[:8]):

            with cols[idx % 4]:

                with st.container(border=True):

                    st.image(
                        img_path,
                        use_container_width=True
                    )

                    st.caption(
                        f"📸 {os.path.basename(img_path)}"
                    )

    else:

        st.info(
            "No overcrowding snapshots captured yet."
        )


# =====================================================
# TAB 3: SYSTEM DATA LOGS
# =====================================================

with tab3:

    st.markdown("### 📄 Recent System Activity")

    st.caption(
        "Latest 25 records from crowd analytics database."
    )

    st.dataframe(
        df.tail(25).iloc[::-1],
        use_container_width=True,
        hide_index=True
    )


# =====================================================
# 12. DASHBOARD FOOTER
# =====================================================

st.divider()

st.caption(
    "🛡️ AI-POWERED SMART CROWD COMMAND CENTER"
)

st.caption(
    "Real-Time Surveillance | Computer Vision | Crowd Analytics"
)


# =====================================================
# 13. AUTO REFRESH
# =====================================================

if auto_refresh:

    time.sleep(1)
    st.rerun()
