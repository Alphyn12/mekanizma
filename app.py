import streamlit as st
from kinematics import FourBarLinkage, SliderCrankMechanism, analyze_cycle
from visuals import draw_mechanism, create_animation_figure, plot_kinematic_curves, plot_transmission_angle
from report_generator import create_pdf
import numpy as np

st.set_page_config(page_title="Dört Çubuk Mekanizması Analizörü", layout="wide")

st.title("Dört Çubuk Mekanizması Kinematik Analizörü")
st.markdown("""
Bu yazılım, mekanizmanın konum, hız, ivme analizlerini ve bağlama açısı değişimlerini simüle eder.
""")

# Sidebar
st.sidebar.header("Mekanizma Tipi")

if 'mech_type_prev' not in st.session_state:
    st.session_state['mech_type_prev'] = "Dört Çubuk Mekanizması"

def on_mech_change():
    pass

mech_type = st.sidebar.selectbox(
    "Tip Seçin", 
    ["Dört Çubuk Mekanizması", "Krank-Biyel Mekanizması"], 
    on_change=on_mech_change,
    key="mech_type_selector"
)

# Configuration Selector (Only for Four-Bar)
# Sub-part of Mechanism Type, so no separator here
if mech_type == "Dört Çubuk Mekanizması":
    config_label = st.sidebar.selectbox(
        "Montaj Konfigürasyonu Seçin", 
        ["Açık Konfigürasyon", "Çapraz Konfigürasyon"],
        index=1,
        help="**Açık Konfigürasyon :** Uzuvların birbirini kesmediği, genelde 'dışa doğru' açık duran hal. (Genellikle Dirsek Aşağı/Dışarı).\n\n**Çapraz Konfigürasyon :** Uzuvların (özellikle biyel ve sarkaç kolunun) birbirinin üzerinden geçtiği hal. (Genellikle Dirsek Yukarı/İçeri)."
    )
    assembly_mode = 1 if config_label == "Açık Konfigürasyon" else -1
else:
    # Slider-Crank: No config selection needed as per user request
    assembly_mode = 1 

st.sidebar.markdown("---")
st.sidebar.header("Mekanizma Parametreleri")

mechanism = None
grashof_status = ""

# DUMMY DEFAULTS
L1, L2, L3, L4 = 0, 0, 0, 0
r, l, e = 0, 0, 0

if mech_type == "Dört Çubuk Mekanizması":
    L1 = st.sidebar.number_input("L1: Sabit Uzuv [mm]", min_value=1.0, value=100.0, step=1.0)
    L2 = st.sidebar.number_input("L2: Krank Uzvu [mm]", min_value=1.0, value=40.0, step=1.0)
    L3 = st.sidebar.number_input("L3: Biyel Kolu [mm]", min_value=1.0, value=80.0, step=1.0)
    L4 = st.sidebar.number_input("L4: Sarkaç Uzvu [mm]", min_value=1.0, value=70.0, step=1.0)
    
    mechanism = FourBarLinkage(L1, L2, L3, L4)
    grashof_status = mechanism.check_grashof()
else:
    r = st.sidebar.number_input("r: Krank Yarıçapı [mm]", min_value=1.0, value=50.0, step=1.0)
    l = st.sidebar.number_input("l: Biyel Uzunluğu [mm]", min_value=1.0, value=200.0, step=1.0)
    e = st.sidebar.number_input("e: Kaçıklık (Offset) [mm]", value=0.0, step=1.0)
    
    L1, L2, L3 = 0, r, l
    mechanism = SliderCrankMechanism(r, l, e)
    grashof_status = "Krank-Biyel"

st.sidebar.markdown("---")
st.sidebar.header("Hareket Parametreleri")

# Theta 2 Input
theta2 = st.sidebar.number_input("Giriş Açısı ($\\theta_2$) [Derece]", min_value=0.0, max_value=360.0, value=45.0, step=1.0, help="Mekanizmanın anlık konumunu belirleyen giriş açısı.")

omega2 = st.sidebar.number_input("Açısal Hız ($\\omega_2$) [rad/s]", value=10.0, step=1.0)
alpha2 = st.sidebar.number_input("Açısal İvme ($\\alpha_2$) [rad/s$^2$]", value=0.0, step=0.1)

# Assembly Mode Selector




# --- CALCULATION LOGIC ---
current_joints = mechanism.get_position(theta2, assembly_mode)

# --- ANALYSIS (COMMON) ---
cycle_stats, cycle_data = analyze_cycle(mechanism, mech_type, omega2, alpha2, assembly_mode)

theta2_range = cycle_data["theta2"]
omega3_list = cycle_data["omega3"]
output_vel_list = cycle_data["output_vel"]
alpha3_list = cycle_data["alpha3"]
output_acc_list = cycle_data["output_acc"]
mu_list = cycle_data["mu"]

# PDF Generation
pdf_bytes = None
if current_joints:
    pdf_type_label = mech_type 
    if mech_type == "Dört Çubuk Mekanizması":
        if current_joints:
             w3_i, w4_i = mechanism.get_velocity(theta2, omega2, assembly_mode)
             a3_i, a4_i = mechanism.get_acceleration(theta2, omega2, alpha2, assembly_mode)
             current_results = {
                 "w3": w3_i, "w4": w4_i, "a3": a3_i, "a4": a4_i,
                 "mu": mechanism.calculate_transmission_angle(theta2, assembly_mode)
             }
        else: current_results = {}
        pdf_filename = create_pdf(L1, L2, L3, L4, omega2, alpha2, pdf_type_label, theta2, current_results, cycle_stats)
        
    else: 
        if current_joints:
             w3_i, vp_i = mechanism.get_velocity(theta2, omega2, assembly_mode)
             a3_i, ap_i = mechanism.get_acceleration(theta2, omega2, alpha2, assembly_mode)
             current_results = {
                 "w3": w3_i, "w4": vp_i, 
                 "a3": a3_i, "a4": ap_i,
                 "mu": 0
             }
        else: current_results = {}
        pdf_filename = create_pdf(0, r, l, 0, omega2, alpha2, pdf_type_label, theta2, current_results, cycle_stats)
    with open(pdf_filename, "rb") as f:
        pdf_bytes = f.read()


# --- STATE MANAGEMENT ---
if 'sim_active' not in st.session_state:
    st.session_state['sim_active'] = False

def toggle_sim():
    st.session_state['sim_active'] = not st.session_state['sim_active']

# --- MAIN LAYOUT ---
if st.session_state['sim_active']:
    # === ANIMATION MODE ===
    st.subheader("Gerçek Zamanlı Mekanizma Simülasyonu")
    with st.spinner("Simülasyon (Animasyon) hazırlanıyor..."):
        anim_fig = create_animation_figure(mechanism, theta2, L1, L2, L3, L4, omega2=omega2, alpha2=alpha2, assembly_mode=assembly_mode)
        if anim_fig:
            st.plotly_chart(anim_fig, use_container_width=True)
            st.markdown("""<div style="text-align: center; border: 1px solid #2e7bcf; background-color: rgba(46, 123, 207, 0.2); padding: 12px; border-radius: 5px; margin-bottom: 10px; color: #e6e6e6;">
                ℹ️ Bu panel; mekanizmanın hareket simülasyonunu, değişen kinematik verilerle (konum, hız, ivme) tam senkronize ve gerçek zamanlı olarak görselleştirir.
            </div>""", unsafe_allow_html=True)
        else:
            st.error("Animasyon oluşturulamadı.")

else:
    # === STATIC MODE ===
    col1, col2 = st.columns([1.5, 1])
    
    # --- RIGHT: ANALYSIS ---
    with col2:
        st.markdown("### Analiz Sonuçları")
        
        # Local Helpers
        def fmt_ang(val): return f"{val:.1f}°" if val is not None else "-"
        def fmt_val(val): return f"{val:.2f}" if val is not None else "-"
        def get_dir_arrow(val):
             if val > 0: return "↺" 
             elif val < 0: return "↻"
             return "-"

        if mech_type == "Dört Çubuk Mekanizması":
            # Row 1
            m_col1, m_col2 = st.columns(2)
            with m_col1: st.metric(label="Giriş Açısı ($\\theta_2$)", value=fmt_ang(theta2))
            with m_col2: st.metric(label="Çıkış Açısı ($\\theta_4$)", value=fmt_ang(current_joints.get('theta4') if current_joints else None))
            
            # Row 2
            m_col3, m_col4 = st.columns(2)
            with m_col3:
                 mu = mechanism.calculate_transmission_angle(theta2, assembly_mode) if current_joints else 0
                 st.metric(label="Bağlama Açısı ($\\mu$)", value=fmt_ang(mu))
            with m_col4:
                 st.write("**Durum**")
                 if "Grashof" in grashof_status and "Non" not in grashof_status: st.success("Grashof")
                 else: st.error("Non-G")

            if current_joints:
                w3, w4 = mechanism.get_velocity(theta2, omega2, assembly_mode)
                a3, a4 = mechanism.get_acceleration(theta2, omega2, alpha2, assembly_mode)
                st.markdown("---")
                v_col1, v_col2 = st.columns(2)
                with v_col1: st.metric(label="Biyel Açısal Hızı ($\\omega_3$) [rad/s]", value=f"{fmt_val(abs(w3))} {get_dir_arrow(w3)}")
                with v_col2: st.metric(label="Sarkaç Açısal Hızı ($\\omega_4$) [rad/s]", value=f"{fmt_val(abs(w4))} {get_dir_arrow(w4)}")
                a_col1, a_col2 = st.columns(2)
                with a_col1: st.metric(label="Biyel Açısal İvmesi ($\\alpha_3$) [rad/s$^2$]", value=f"{fmt_val(abs(a3))} {get_dir_arrow(a3)}")
                with a_col2: st.metric(label="Sarkaç Açısal İvmesi ($\\alpha_4$) [rad/s$^2$]", value=f"{fmt_val(abs(a4))} {get_dir_arrow(a4)}")

        else: # Slider Crank
            kin = mechanism.calculate_kinematics(theta2, omega2, alpha2, assembly_mode) if current_joints else None
            m_col1, m_col2 = st.columns(2)
            with m_col1: st.metric(label="Giriş Açısı ($\\theta_2$)", value=fmt_ang(theta2))
            with m_col2: st.metric(label="Biyel Açısı ($\\theta_3$)", value=fmt_ang(abs(kin.get('theta3')) if kin else None))
            m_col3, m_col4 = st.columns(2)
            with m_col3:
                 st.write("**Durum**")
                 if current_joints: st.success("Çözüldü")
                 else: st.error("Kilitli")
            
            if kin:
                st.markdown("---")
                def get_lin_arrow(val): return "➡" if val > 0 else "⬅" if val < 0 else "-"
                v_col1, v_col2 = st.columns(2)
                with v_col1: st.metric(label="Piston Hızı ($V_P$) [mm/s]", value=f"{fmt_val(abs(kin.get('v_piston')))} {get_lin_arrow(kin.get('v_piston'))}")
                with v_col2: st.metric(label="Biyel Açısal Hızı ($\\omega_3$) [rad/s]", value=f"{fmt_val(abs(kin.get('omega3')))} {get_dir_arrow(kin.get('omega3'))}")
                a_col1, a_col2 = st.columns(2)
                with a_col1: st.metric(label="Piston İvmesi ($a_P$) [mm/s$^2$]", value=f"{fmt_val(abs(kin.get('a_piston')))} {get_lin_arrow(kin.get('a_piston'))}")
                with a_col2: st.metric(label="Biyel Açısal İvmesi ($\\alpha_3$) [rad/s$^2$]", value=f"{fmt_val(abs(kin.get('alpha3')))} {get_dir_arrow(kin.get('alpha3'))}")

        # Coords
        if current_joints:
             st.markdown("---")
             st.markdown("**Mafsal Koordinatları [mm]**")
             cc1, cc2 = st.columns(2)
             if mech_type == "Dört Çubuk Mekanizması":
                  with cc1: st.metric(label="$A$ Noktası (Krank)", value=f"({current_joints['A'][0]:.3f}, {current_joints['A'][1]:.3f})")
                  with cc2: st.metric(label="$B$ Noktası (Biyel-Sarkaç)", value=f"({current_joints['B'][0]:.3f}, {current_joints['B'][1]:.3f})")
             else:
                  with cc1: st.metric(label="$B$ Noktası (Krank-Biyel)", value=f"({current_joints['B'][0]:.3f}, {current_joints['B'][1]:.3f})")
                  with cc2: st.metric(label="$C$ Noktası (Piston)", value=f"({current_joints['C'][0]:.3f}, {current_joints['C'][1]:.3f})")

    # --- LEFT: STATIC CHART ---
    with col1:
        st.subheader("Statik Görünüm")
        if current_joints:
             # Layout Containers (Chart Top, Controls Bottom)
            chart_container = st.container()
            controls_container = st.container()
            
            # 1. Define Controls
            with controls_container:
                st.write("")
                v_col1, v_col2, v_col3 = st.columns(3)
                with v_col1: show_labels = st.toggle("Uzuv Etiketleri", value=True)
                with v_col2: show_angles = st.toggle("Açı Göstergeleri", value=True)
                with v_col3: show_motion = st.toggle("Açısal Hız/İvme Yönü", value=True)
            
            # 2. Draw Chart
            with chart_container:
                 fig = draw_mechanism(current_joints, L1, L2, L3, L4, omega2, alpha2, assembly_mode, show_labels, show_angles, show_motion)
                 st.plotly_chart(fig, use_container_width=True)
        else:
            st.error("Bu açıda mekanizma kurulamıyor.")

# --- TOOLBAR ---
st.markdown("---")
with st.container():
    t_col1, t_col2, t_col3, t_col4 = st.columns([1, 2, 2, 1])
    with t_col2:
        btn_lbl = "⏹ Hareket Simülasyonunu Durdur" if st.session_state['sim_active'] else "▶️ Hareket Simülasyonunu Çalıştır"
        # User requested: Stop->Light Red (Primary), Run->Export Color (Secondary)
        btn_typ = "primary" if st.session_state['sim_active'] else "secondary"
        st.button(btn_lbl, key="main_sim_toggle", type=btn_typ, on_click=toggle_sim, use_container_width=True)
    with t_col3:
        if pdf_bytes:
            st.download_button("📥 Analiz Raporunu Dışa Aktar", data=pdf_bytes, file_name="Rapor.pdf", mime="application/pdf", use_container_width=True, key="pdf_dl")
        else:
            st.button("📥 Analiz Raporunu Dışa Aktar", disabled=True, use_container_width=True, key="pdf_dl_dis")

# --- KİNEMATİK GRAFİKLER ---
st.markdown("---")
st.subheader("Kinematik Grafikler")

if any(v is not None for v in omega3_list):
    fig_vel, fig_acc = plot_kinematic_curves(theta2_range, omega3_list, output_vel_list, alpha3_list, output_acc_list, mech_type=mech_type)
    
    # Graphics are now styled in visuals.py
    st.plotly_chart(fig_vel, use_container_width=True)
    
    # SAFE STATS DISPLAY with ANGLE
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.info(f"Maks. Biyel Hızı ($\\omega_3$): {cycle_stats.get('max_w3', 0):.2f} rad/s (@ {cycle_stats.get('max_w3_angle', 0):.0f}°)")
    with col_s2:
        if mech_type == "Dört Çubuk Mekanizması":
            st.info(f"Maks. Sarkaç Açısal Hızı ($\\omega_4$): {cycle_stats.get('max_w4', 0):.2f} rad/s (@ {cycle_stats.get('max_w4_angle', 0):.0f}°)")
        else:
            st.info(f"Maks. Piston Hızı ($V_P$): {cycle_stats.get('max_v_piston', 0):.2f} mm/s (@ {cycle_stats.get('max_v_piston_angle', 0):.0f}°)")

    st.plotly_chart(fig_acc, use_container_width=True)
    
    col_a1, col_a2 = st.columns(2)
    with col_a1:
        st.info(f"Maks. Biyel İvmesi ($\\alpha_3$): {cycle_stats.get('max_alpha3', 0):.2f} rad/s$^2$ (@ {cycle_stats.get('max_alpha3_angle', 0):.0f}°)")
    with col_a2:
        if mech_type == "Dört Çubuk Mekanizması":
            st.info(f"Maks. Sarkaç Açısal İvmesi ($\\alpha_4$): {cycle_stats.get('max_alpha4', 0):.2f} rad/s$^2$ (@ {cycle_stats.get('max_alpha4_angle', 0):.0f}°)")
        else:
            st.info(f"Maks. Piston İvmesi ($a_P$): {cycle_stats.get('max_a_piston', 0):.2f} mm/s$^2$ (@ {cycle_stats.get('max_a_piston_angle', 0):.0f}°)")

    # Transmission Angle
    if mech_type == "Dört Çubuk Mekanizması":
         fig_mu = plot_transmission_angle(theta2_range, mu_list)
         st.plotly_chart(fig_mu, use_container_width=True)
         # Caption removed as requested

# --- FOOTER ---
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666; padding: 10px;'>
        <p style='margin: 0; font-weight: bold;'>Geliştiren: Barış KIRLI</p>
        <p style='margin: 0; font-size: 0.9em;'>Trakya Üniversitesi Makine Mühendisliği Bölümü Öğrencisi</p>
    </div>
    """,
    unsafe_allow_html=True
)
