from fpdf import FPDF
import tempfile
import datetime

def clean_text(text):
    """
    Türkçe karakterleri Latin-1 uyumlu İngilizce karakterlere dönüştürür.
    FPDF'in standart fontuyla çökmeden çalışmasını sağlar.
    """
    if not isinstance(text, str):
        text = str(text)
    
    replacements = {
        'ı': 'i', 'İ': 'I',
        'ğ': 'g', 'Ğ': 'G',
        'ü': 'u', 'Ü': 'U',
        'ş': 's', 'Ş': 'S',
        'ö': 'o', 'Ö': 'O',
        'ç': 'c', 'Ç': 'C',
    }
    for search, replace in replacements.items():
        text = text.replace(search, replace)
    
    # FPDF'in encode edebilmesi için latin-1'e zorla, yapamazsa ? koy
    return text.encode('latin-1', 'replace').decode('latin-1')

class PDFReport(FPDF):
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(128, 128, 128)
        txt = clean_text('Bu rapor Python & Streamlit altyapısı ile otomatik oluşturulmuştur.')
        self.cell(0, 10, txt, 0, 0, 'C')

def create_table_header(pdf, header_labels, col_widths):
    pdf.set_font('Arial', 'B', 10)
    pdf.set_fill_color(240, 240, 240) # Light Gray
    pdf.set_text_color(0, 0, 0)
    for i, label in enumerate(header_labels):
        pdf.cell(col_widths[i], 8, clean_text(label), 1, 0, 'C', True)
    pdf.ln()

def create_table_row(pdf, row_data, col_widths):
    pdf.set_font('Arial', '', 10)
    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(0, 0, 0)
    for i, data in enumerate(row_data):
        text = str(data)
        pdf.cell(col_widths[i], 8, clean_text(text), 1, 0, 'C', False)
    pdf.ln()

def create_pdf(L1, L2, L3, L4, omega2, alpha2, mech_type, theta2_inst, inst_results, cycle_stats):
    pdf = PDFReport()
    pdf.add_page()
    pdf.set_auto_page_break(auto=False, margin=0)
    
    # --- HEADER ---
    pdf.set_font('Arial', 'B', 14)
    # Dynamic Title
    title = 'DORT CUBUK MEKANIZMASI ANALIZ RAPORU' if "4" in str(mech_type) or "Dört" in str(mech_type) else 'KRANK-BIYEL MEKANIZMASI ANALIZ RAPORU'
    pdf.cell(0, 10, clean_text(title), 0, 1, 'C')
    
    pdf.set_font('Arial', 'I', 9)
    current_time = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    pdf.cell(0, 5, clean_text(f'Rapor Tarihi: {current_time}'), 0, 1, 'R')
    
    # Thick Horizontal Line
    pdf.set_line_width(0.5)
    pdf.line(10, 25, 200, 25)
    pdf.set_line_width(0.2) # Reset to thin
    pdf.ln(10)
    
    # --- SECTION 1: SYSTEM PARAMETERS ---
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, clean_text('1. SİSTEM PARAMETRELERİ'), 0, 1, 'L')
    pdf.ln(2)
    
    col_w_params = [45, 45, 45, 55] 
    
    create_table_header(pdf, ['Parametre', 'Değer', 'Parametre', 'Değer'], col_w_params)
    
    create_table_row(pdf, [
        'Sabit Uzuv (L1)', f'{L1} mm', 
        'Giriş Hızı (w2)', f'{omega2} rad/s'
    ], col_w_params)
    
    create_table_row(pdf, [
        'Krank (L2)', f'{L2} mm', 
        'Giriş İvmesi (a2)', f'{alpha2} rad/s^2'
    ], col_w_params)
    
    mech_name_short = str(mech_type)[0:25]
    create_table_row(pdf, [
        'Biyel (L3)', f'{L3} mm', 
        'Mekanizma Tipi', mech_name_short
    ], col_w_params)
    
    create_table_row(pdf, [
        'Sarkaç (L4)', f'{L4} mm', 
        '', ''
    ], col_w_params)
    
    pdf.ln(10)
    
    # --- SECTION 2: CYCLE PERFORMANCE ---
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, clean_text('2. ÇEVRİM BOYUNCA EKSTREMLER (0-360 DERECE)'), 0, 1, 'L')
    pdf.ln(2)
    
    col_w_cycle = [80, 50, 60]
    
    is_slider = "Krank" in str(mech_type)
    
    create_table_header(pdf, ['Veri Tipi', 'Maksimum Değer', 'Gerçekleştiği Açı / Aralık'], col_w_cycle)
    
    # Safe getters for stats
    def get_stat(key, fmt_str="{:.2f}"):
        val = cycle_stats.get(key)
        if val is None: return "N/A"
        try:
            return fmt_str.format(val)
        except:
            return str(val)

    # 1. Biyel Speed
    create_table_row(pdf, [
        'Maks. Biyel Hızı (w3)', 
        f"{get_stat('max_w3')} rad/s", 
        f"@ {get_stat('max_w3_angle', '{:.1f}')} deg"
    ], col_w_cycle)
    
    # 2. Output Speed
    if not is_slider:
        create_table_row(pdf, [
            'Maks. Çıkış Hızı (w4)', 
            f"{get_stat('max_w4')} rad/s", 
            f"@ {get_stat('max_w4_angle', '{:.1f}')} deg"
        ], col_w_cycle)
    else:
         create_table_row(pdf, [
            'Maks. Piston Hızı (Vp)', 
            f"{get_stat('max_v_piston')} mm/s", 
            f"@ {get_stat('max_v_piston_angle', '{:.1f}')} deg"
        ], col_w_cycle)

    # 3. Biyel Accel
    create_table_row(pdf, [
        'Maks. Biyel İvmesi (alpha3)', 
        f"{get_stat('max_alpha3')} rad/s^2", 
        f"@ {get_stat('max_alpha3_angle', '{:.1f}')} deg"
    ], col_w_cycle)
    
    # 4. Output Accel
    if not is_slider:
        create_table_row(pdf, [
            'Maks. Çıkış İvmesi (alpha4)', 
            f"{get_stat('max_a4')} rad/s^2", 
            f"@ {get_stat('max_a4_angle', '{:.1f}')} deg"
        ], col_w_cycle)
    else:
        create_table_row(pdf, [
            'Maks. Piston İvmesi (Ap)', 
            f"{get_stat('max_a_piston')} mm/s^2", 
            f"@ {get_stat('max_a_piston_angle', '{:.1f}')} deg"
        ], col_w_cycle)

    # 5. Transmission Angle (Only 4-Bar)
    if not is_slider:
        min_mu = get_stat('min_mu', '{:.1f}')
        max_mu = get_stat('max_mu', '{:.1f}')
        create_table_row(pdf, [
            'Bağlama Açısı Aralığı (mu)', 
            f"{min_mu} - {max_mu} deg", 
            "Tüm Çevrim"
        ], col_w_cycle)
        
    pdf.ln(10)
    
    # --- SECTION 3: INSTANT ANALYSIS ---
    pdf.set_font('Arial', 'B', 12)
    label_sec3 = f'3. SEÇİLEN AÇIDAKİ DETAYLI ANALİZ (Theta2 = {theta2_inst} deg)'
    pdf.cell(0, 8, clean_text(label_sec3), 0, 1, 'L')
    pdf.ln(2)
    
    col_w_inst = [95, 95]
    create_table_header(pdf, ['Parametre', 'Değer'], col_w_inst)
    
    # Use .get() for results too
    w3_i = inst_results.get('w3', 0)
    a3_i = inst_results.get('a3', 0)
    w4_i = inst_results.get('w4', 0) # w4 or Vp
    a4_i = inst_results.get('a4', 0) # a4 or Ap
    mu_i = inst_results.get('mu', 0)
    
    create_table_row(pdf, ['Biyel Hızı (w3)', f"{w3_i:.2f} rad/s"], col_w_inst)
    
    if not is_slider:
        create_table_row(pdf, ['Çıkış Hızı (w4)', f"{w4_i:.2f} rad/s"], col_w_inst)
    else:
        create_table_row(pdf, ['Piston Hızı (Vp)', f"{w4_i:.2f} mm/s"], col_w_inst)
        
    create_table_row(pdf, ['Biyel İvmesi (alpha3)', f"{a3_i:.2f} rad/s^2"], col_w_inst)
    
    if not is_slider:
        create_table_row(pdf, ['Çıkış İvmesi (alpha4)', f"{a4_i:.2f} rad/s^2"], col_w_inst)
        create_table_row(pdf, ['Bağlama Açısı (mu)', f"{mu_i:.2f} deg"], col_w_inst)
    else:
        create_table_row(pdf, ['Piston İvmesi (Ap)', f"{a4_i:.2f} mm/s^2"], col_w_inst)
        
    filename = f"kinematik_analiz_raporu_{datetime.datetime.now().strftime('%H%M%S')}.pdf"
    pdf.output(filename)
    return filename
