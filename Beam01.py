import streamlit as st
import numpy as np
import plotly.graph_objects as go
import pandas as pd

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="ProBeam Analyzer", layout="wide")
st.markdown("""
    <style>
    .main { font-family: 'Helvetica', sans-serif; }
    h1 { color: #2c3e50; }
    </style>
    """, unsafe_allow_html=True)

# --- VERİ KÜTÜPHANELERİ ---
CONCRETE_DATA = {
    "C20/25": 30, "C25/30": 31, "C30/37": 33, "C35/45": 34,
    "C40/50": 35, "C45/55": 36, "C50/60": 37, "C60/75": 39
}
STEEL_DATA = {"S235": 210, "S275": 210, "S355": 210}

# Standart Profil Örnekleri (A: cm2, I: cm4)
STEEL_PROFILES = {
    "IPE200": {"A": 28.5, "I": 1943}, "IPE300": {"A": 53.8, "I": 8356},
    "HEA200": {"A": 53.8, "I": 3692}, "HEB200": {"A": 78.1, "I": 5696},
    "Kutu 100x100x5": {"A": 18.36, "I": 279}, "Boru 114x4": {"A": 13.8, "I": 211}
}

# --- ARAYÜZ ---
st.title("🏗️ ProBeam: Sürekli Kiriş Analiz Sistemi")
st.sidebar.header("Girdi Parametreleri")

# 1. Geometri Girdileri
with st.sidebar.expander("Geometri ve Mesnetler", expanded=True):
    n_spans = st.number_input("Açıklık Sayısı", min_value=1, value=2)
    left_cant = st.number_input("Sol Konsol (m)", value=0.0)
    right_cant = st.number_input("Sağ Konsol (m)", value=0.0)
    
    diff_check = st.checkbox("Farklı Açıklık/Kesit Var")

spans = []
sections = []

if not diff_check:
    col1, col2 = st.columns(2)
    L_common = col1.number_input("Tüm Açıklık Boyları (m)", value=5.0)
    sect_common = col2.selectbox("Ortak Kesit Seçimi", list(STEEL_PROFILES.keys()))
    spans = [L_common] * n_spans
    sections = [sect_common] * n_spans
else:
    for i in range(n_spans):
        col1, col2 = st.columns(2)
        L = col1.number_input(f"{i+1}. Açıklık Boyu (m)", value=5.0, key=f"L_{i}")
        S = col2.selectbox(f"{i+1}. Kesit", list(STEEL_PROFILES.keys()), key=f"S_{i}")
        spans.append(L)
        sections.append(S)

# 2. Malzeme ve Yükler
with st.sidebar.expander("Malzeme ve Kombinasyon"):
    mat_type = st.radio("Malzeme", ["Betonarme", "Çelik"])
    if mat_type == "Betonarme":
        grade = st.selectbox("Beton Sınıfı", list(CONCRETE_DATA.keys()))
        E = CONCRETE_DATA[grade] * 1000
    else:
        grade = st.selectbox("Çelik Sınıfı", list(STEEL_DATA.keys()))
        E = STEEL_DATA[grade] * 1000

    combo = st.text_input("Kombinasyon (Örn: 1.35G + 1.5Q)", "1.35G + 1.5Q")

# 3. Yükler
st.subheader("Yük Tanımlamaları")
q_loads = []
for i in range(n_spans):
    q = st.number_input(f"{i+1}. Açıklık Yayılı Yükü (kN/m)", value=10.0, key=f"q_{i}")
    q_loads.append(q)

# --- ANALİZ (Basitleştirilmiş Solver) ---
# Gerçek uygulamada buraya matris deplasman yöntemi entegre edilir.
# Şimdilik görselleştirme için örnek bir fonksiyon kullanıyoruz.
total_L = sum(spans)
x = np.linspace(0, total_L, 200)
# Örnek Moment Hesabı (Parabolik)
y_m = -15 * np.sin(np.pi * x / total_L) * (x * (total_L - x))

# --- GÖRSELLEŞTİRME (Plotly ile İnteraktif) ---
st.subheader("Analiz Sonuçları (İnteraktif Grafik)")

fig = go.Figure()
fig.add_trace(go.Scatter(x=x, y=y_m, fill='tozeroy', line_color='firebrick', name='Moment (M)'))
fig.update_layout(
    title=f"Eğilme Momenti Diyagramı ({combo})",
    xaxis_title="Kiriş Boyu (m)",
    yaxis_title="Moment (kNm)",
    template="plotly_white",
    yaxis=dict(autorange="reversed") # Moment çekme tarafında
)
st.plotly_chart(fig, use_container_width=True)

st.success(f"Analiz tamamlandı. Malzeme: {grade}, Toplam Uzunluk: {total_L}m")
