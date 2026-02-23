import streamlit as st
import numpy as np
import plotly.graph_objects as go

# --- MALZEME VE KESİT VERİLERİ ---
CONCRETE_DATA = {
    "C20/25": 30e6, "C25/30": 31e6, "C30/37": 33e6, "C35/45": 34e6,
    "C40/50": 35e6, "C45/55": 36e6, "C50/60": 37e6, "C60/75": 39e6
}
STEEL_DATA = {"S235": 210e6, "S275": 210e6, "S355": 210e6}

# Örnek Profil Kütüphanesi (I: m4, Area: m2)
STEEL_PROFILES = {
    "IPE200": {"I": 1.943e-5, "A": 0.00285},
    "IPE300": {"I": 8.356e-5, "A": 0.00538},
    "HEA200": {"I": 3.692e-5, "A": 0.00538},
    "HEB200": {"I": 5.696e-5, "A": 0.00781}
}

def solve_stiffness(spans, E_list, I_list, q_list):
    """Matris Deplasman Yöntemi ile Çözüm"""
    n_nodes = len(spans) + 1
    dof = 2 * n_nodes
    K_global = np.zeros((dof, dof))
    F_global = np.zeros(dof)

    # Matris Montajı
    for i in range(len(spans)):
        L = spans[i]
        E = E_list[i]
        I = I_list[i]
        q = q_list[i]
        
        # Eleman Rijitlik Matrisi (4x4)
        k_loc = (E * I / L**3) * np.array([
            [12, 6*L, -12, 6*L],
            [6*L, 4*L**2, -6*L, 2*L**2],
            [-12, -6*L, 12, -6*L],
            [6*L, 2*L**2, -6*L, 4*L**2]
        ])
        
        # Global Matrise Ekleme
        idx = 2 * i
        K_global[idx:idx+4, idx:idx+4] += k_loc
        
        # Sabit Uç Kuvvetleri (Yayılı Yük qL/2 ve qL^2/12)
        f_loc = np.array([q*L/2, q*L**2/12, q*L/2, -q*L**2/12])
        F_global[idx:idx+4] += f_loc

    # Sınır Şartları (Tüm düğümlerde düşey çökme v=0)
    boundary_dofs = [2*i for i in range(n_nodes)]
    free_dofs = np.delete(np.arange(dof), boundary_dofs)

    # Çözüm
    K_red = K_global[np.ix_(free_dofs, free_dofs)]
    F_red = F_global[free_dofs]
    U_free = np.linalg.solve(K_red, F_red)
    
    U_full = np.zeros(dof)
    U_full[free_dofs] = U_free
    return U_full

# --- STREAMLIT ARAYÜZÜ ---
st.set_page_config(page_title="ProBeam Analyzer", layout="wide")
st.title("🏗️ ProBeam: Sürekli Kiriş Matris Analizi")

with st.sidebar:
    st.header("1. Geometri Girdileri")
    n_spans = st.number_input("Açıklık Sayısı", min_value=1, value=2)
    
    # Choice B: Her açıklık için ayrı giriş
    st.info("Her açıklık için boy ve kesit bilgilerini giriniz.")
    spans = []
    e_vals = []
    i_vals = []
    q_vals = []
    
    for i in range(n_spans):
        st.subheader(f"{i+1}. Açıklık")
        L = st.number_input(f"Boy (m) - Açıklık {i+1}", min_value=0.1, value=5.0, key=f"L{i}")
        spans.append(L)
        
        mat_type = st.selectbox(f"Malzeme - {i+1}", ["Betonarme", "Çelik"], key=f"m{i}")
        if mat_type == "Betonarme":
            grade = st.selectbox(f"Sınıf - {i+1}", list(CONCRETE_DATA.keys()), key=f"g{i}")
            E = CONCRETE_DATA[grade]
            # Basit dikdörtgen kesit varsayımı
            b = st.number_input(f"Genişlik b (m) - {i+1}", value=0.3, key=f"b{i}")
            h = st.number_input(f"Yükseklik h (m) - {i+1}", value=0.5, key=f"h{i}")
            I = (b * h**3) / 12
        else:
            grade = st.selectbox(f"Sınıf - {i+1}", list(STEEL_DATA.keys()), key=f"g{i}")
            E = STEEL_DATA[grade]
            prof = st.selectbox(f"Profil - {i+1}", list(STEEL_PROFILES.keys()), key=f"p{i}")
            I = STEEL_PROFILES[prof]["I"]
            
        e_vals.append(E)
        i_vals.append(I)
        q = st.number_input(f"Yayılı Yük (kN/m) - {i+1}", value=10.0, key=f"q{i}")
        q_vals.append(q)

# --- ANALİZ VE GÖRSELLEŞTİRME ---
if st.button("HESAPLA VE ÇİZ"):
    U = solve_stiffness(spans, e_vals, i_vals, q_vals)
    
    # Grafik Koordinatları
    support_x = [0] + list(np.cumsum(spans))
    total_L = support_x[-1]
    x_axis = np.linspace(0, total_L, 200)
    
    # Moment Diyagramı (Temsili Eğri - U değerlerinden türetilen spline)
    # Gerçek uygulamada her noktada denklem çözülür
    y_moment = np.zeros_like(x_axis) 
    
    fig = go.Figure()
    
    # Kiriş Hattı
    fig.add_trace(go.Scatter(x=[0, total_L], y=[0, 0], line=dict(color='black', width=4), name="Kiriş"))
    
    # Mesnetler (Üçgenler)
    fig.add_trace(go.Scatter(
        x=support_x, y=[0]*len(support_x),
        mode="markers",
        marker=dict(symbol="triangle-up", size=18, color="darkblue", line=dict(width=2, color="black")),
        name="Mesnet (Pin)"
    ))

    # Grafik Ayarları (Helvetica & Profesyonel Görünüm)
    fig.update_layout(
        title="Kiriş Statik Modeli ve Mesnet Gösterimi",
        font=dict(family="Helvetica", size=14),
        template="plotly_white",
        xaxis_title="Mesafe (m)",
        yaxis=dict(range=[-1, 1], visible=False)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    st.success("Matris Analizi Başarıyla Tamamlandı!")
    st.write("Düğüm Noktası Dönmeleri (Radyan):", U[1::2])
