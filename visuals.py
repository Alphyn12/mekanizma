import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

# --- STYLE CONSTANTS ---
COLOR_L2 = '#0074D9'    # Parlak Mavi
COLOR_L3 = '#2ECC40'    # Parlak Yeşil
COLOR_L4 = '#FF4136'    # Parlak Kırmızı
COLOR_GROUND = '#444444'
COLOR_PISTON = '#FF851B' # Turuncu
COLOR_JOINT_FILL = 'white'
COLOR_JOINT_LINE = 'black'

WIDTH_LINK = 15
WIDTH_GROUND = 8
SIZE_JOINT = 20
SIZE_PISTON = 40

def calc_angle_deg(p1, p2):
    """Calculates angle of vector p1->p2 in degrees."""
    return np.degrees(np.arctan2(p2[1]-p1[1], p2[0]-p1[0]))

def create_angle_arc(center, radius, start_angle, end_angle, color, label=None, fill_color='rgba(255, 255, 255, 0.1)', text_size=12):
    """Creates a filled arc sector for angle visualization."""
    # Normalize angles
    t = np.linspace(start_angle, end_angle, 20)
    x = center[0] + radius * np.cos(np.radians(t))
    y = center[1] + radius * np.sin(np.radians(t))
    
    # Close the polygon for filling
    x_poly = np.concatenate(([center[0]], x, [center[0]]))
    y_poly = np.concatenate(([center[1]], y, [center[1]]))
    
    # Text position (midpoint of arc)
    mid_angle = (start_angle + end_angle) / 2
    txt_x = center[0] + (radius * 1.3) * np.cos(np.radians(mid_angle))
    txt_y = center[1] + (radius * 1.3) * np.sin(np.radians(mid_angle))
    
    sector = go.Scatter(
        x=x_poly, y=y_poly, 
        mode='lines', 
        fill='toself', 
        fillcolor=fill_color, 
        line=dict(color=color, width=1, dash='dot'), 
        hoverinfo='skip',
        showlegend=False
    )
    
    annotation = None
    if label:
        annotation = dict(
            x=txt_x, y=txt_y, 
            text=f"<b>{label}</b>", 
            showarrow=False, 
            font=dict(size=text_size, color=color, family="Arial"),
            bgcolor="rgba(0,0,0,0.5)",
            borderpad=2
        )
        
    return sector, annotation

def create_motion_arrow(center, radius, value, color, label, offset_angle=135):
    """
    Creates a curved arrow indicating rotation direction.
    value: positive for CCW, negative for CW.
    offset_angle: angle where the arrow is placed (0-360).
    """
    if abs(value) < 0.001: return [] # No motion
    
    # Direction
    is_ccw = value > 0
    
    # Arc span (e.g. 60 degrees)
    span = 60
    if is_ccw:
        start = offset_angle - span/2
        end = offset_angle + span/2
        arrow_pos_angle = end
        # Arrow points tangent value + 90
        marker_angle = (arrow_pos_angle + 90) % 360
    else:
        start = offset_angle + span/2
        end = offset_angle - span/2
        arrow_pos_angle = end
        # Arrow points tangent value - 90
        marker_angle = (arrow_pos_angle - 90) % 360
        
    # Generate Arc Points
    t = np.linspace(start, end, 15)
    x = center[0] + radius * np.cos(np.radians(t))
    y = center[1] + radius * np.sin(np.radians(t))
    
    # Line Trace
    traces = []
    traces.append(go.Scatter(
        x=x, y=y, mode='lines', 
        line=dict(color=color, width=3), 
        hoverinfo='skip', showlegend=False
    ))
    
    # Arrow Head (Triangle)
    ax = center[0] + radius * np.cos(np.radians(arrow_pos_angle))
    ay = center[1] + radius * np.sin(np.radians(arrow_pos_angle))
    
    traces.append(go.Scatter(
        x=[ax], y=[ay], mode='markers',
        marker=dict(symbol="triangle-up", size=12, color=color, angle=marker_angle-90), # -90 correction for 'triangle-up' base
        hoverinfo='skip', showlegend=False
    ))
    
    # Label
    lx = center[0] + (radius * 1.3) * np.cos(np.radians(offset_angle))
    ly = center[1] + (radius * 1.3) * np.sin(np.radians(offset_angle))
    
    traces.append(go.Scatter(
        x=[lx], y=[ly], mode='text',
        text=[f"<b>{label}</b>"],
        textfont=dict(size=14, color=color),
        hoverinfo='skip', showlegend=False
    ))
    
    return traces

def draw_mechanism(joints, L1, L2, L3, L4, omega2=0, alpha2=0, assembly_mode=1, show_labels=True, show_angles=True, show_motion=True):
    """
    Draws the 4-bar linkage using Plotly (Static Frame).
    """
    if joints is None:
        fig = go.Figure()
        return fig

    O2 = joints["O2"]
    
    fig = go.Figure()

    # --- INPUT MOTION ARROWS (Applicable to both types) ---
    # Will append at end if show_motion is True
    
    if "C" in joints: # Slider-Crank
        B, C = joints["B"], joints["C"]
        
        # Piston Dimensions (mm)
        piston_h = 30 
        piston_w = 60 
        
        # Ground Line Logic
        ground_y = 0 
        
        # Piston Shape Coordinates (Centered at C)
        px = [C[0] - piston_w/2, C[0] + piston_w/2, C[0] + piston_w/2, C[0] - piston_w/2, C[0] - piston_w/2]
        py = [C[1] - piston_h/2, C[1] - piston_h/2, C[1] + piston_h/2, C[1] + piston_h/2, C[1] - piston_h/2]
        
        # Ground Line Length
        gx_start = -50 
        gx_end = L2 + L3 + 50 
        
        # 0. Ground
        fig.add_trace(go.Scatter(x=[gx_start, gx_end], y=[ground_y, ground_y], mode='lines', line=dict(color='gray', width=4, dash='dash'), name='Zemin'))
        
        # 1. Piston Body
        fig.add_trace(go.Scatter(x=px, y=py, mode='lines', fill='toself', fillcolor=COLOR_PISTON, line=dict(color='black', width=2), name='Piston'))
        
        # 2. Links (Order: L2, L4, L3 - Coupler on Top)
        fig.add_trace(go.Scatter(x=[O2[0], B[0]], y=[O2[1], B[1]], mode='lines+markers', line=dict(color=COLOR_L2, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L2), name='Krank'))
        if "C" not in joints: # 4-Bar Rocker (Just in case logic flows here erroneously, but controlled by if/else)
             fig.add_trace(go.Scatter(x=[B[0], O4[0]], y=[B[1], O4[1]], mode='lines+markers', line=dict(color=COLOR_L4, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L4), name='Sarkaç'))
        
        # Coupler (L3) - Top Link
        if "C" in joints:
             fig.add_trace(go.Scatter(x=[B[0], C[0]], y=[B[1], C[1]], mode='lines+markers', line=dict(color=COLOR_L3, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L3), name='Biyel'))
        else:
             fig.add_trace(go.Scatter(x=[A[0], B[0]], y=[A[1], B[1]], mode='lines+markers', line=dict(color=COLOR_L3, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L3), name='Biyel'))

        # 3. Joints (All - Top Layer)
        if "C" in joints:
             fig.add_trace(go.Scatter(x=[O2[0], B[0], C[0]], y=[O2[1], B[1], C[1]], mode='markers', marker=dict(size=SIZE_JOINT, color=COLOR_JOINT_FILL, line=dict(width=3, color=COLOR_JOINT_LINE)), name='Mafsallar'))
        else:
             fig.add_trace(go.Scatter(x=[O2[0], A[0], B[0], O4[0]], y=[O2[1], A[1], B[1], O4[1]], mode='markers', marker=dict(size=SIZE_JOINT, color=COLOR_JOINT_FILL, line=dict(width=3, color=COLOR_JOINT_LINE)), name='Mafsallar'))
        
        # ANNOTATIONS (Slider-Crank) - Modern & Scientific
        font_style = dict(family="Arial, sans-serif", size=14, color="white")
        
        # Joints
        fig.add_annotation(x=O2[0], y=O2[1], text="<b>O₂</b>", showarrow=False, yshift=-25, font=font_style)
        fig.add_annotation(x=B[0], y=B[1], text="<b>B</b>", showarrow=False, yshift=40, font=font_style)
        fig.add_annotation(x=C[0], y=C[1], text="<b>C</b>", showarrow=False, yshift=25, font=font_style)
        
        # Links
        if show_labels:
            fig.add_annotation(x=(O2[0]+B[0])/2, y=(O2[1]+B[1])/2, text="<b>Krank</b> (L2)", showarrow=True, arrowhead=0, ax=20, ay=-20, font=dict(color=COLOR_L2, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_L2, borderwidth=1, borderpad=4)
            fig.add_annotation(x=(B[0]+C[0])/2, y=(B[1]+C[1])/2, text="<b>Biyel</b> (L3)", showarrow=True, arrowhead=0, ax=20, ay=20, font=dict(color=COLOR_L3, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_L3, borderwidth=1, borderpad=4)
            fig.add_annotation(x=C[0], y=C[1]-piston_h, text="<b>Piston</b>", showarrow=False, yshift=-10, font=dict(color=COLOR_PISTON, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_PISTON, borderwidth=1, borderpad=4)

        if show_angles:
            # --- ANGLES (Slider-Crank) ---
            # Dynamic Scaled Radius (approx 20% of smallest moving link, but clamped)
            scale_ref = min(L2, L3)
            arc_radius = max(scale_ref * 0.25, 15)
            
            # 1. Theta 2 (at O2)
            theta2_deg = calc_angle_deg(O2, B)
            # Handle wraparound if needed for nicer arc (0 to theta2)
            start_t2, end_t2 = 0, theta2_deg
            if end_t2 < 0: end_t2 += 360
            
            arc_t2, ann_t2 = create_angle_arc(O2, arc_radius, 0, end_t2, COLOR_L2, "θ₂", text_size=16)
            fig.add_trace(arc_t2)
            if ann_t2: 
                 # Manual adjustment to prevent overlap if angle is small
                 if abs(end_t2) < 20: ann_t2['x'] += 10; ann_t2['y'] += 10
                 fig.add_annotation(ann_t2)

            # 2. Theta 3 (Show at C for better visual "Ground" reference)
            # Vector C->B (Connecting Rod)
            t3_radius = arc_radius * 3.0
            
            fig.add_shape(type="line", x0=C[0]-t3_radius*1.2, y0=C[1], x1=C[0]+t3_radius*0.5, y1=C[1], line=dict(color="gray", width=1, dash="dot"))
            
            angle_CB = calc_angle_deg(C, B) # Angle of Rod pointing back to Crank
            
            # Smart Arc Logic for Theta 3 (ALWAYS Acute with Horizontal)
            # 1. Normalize angle to 0-360
            ang = angle_CB
            if ang < 0: ang += 360
            
            # 2. Find Closest Horizontal Ref
            # If in Q2/Q3 (90-270), closest is 180.
            # If in Q1/Q4 (<90 or >270), closest is 0 (or 360).
            
            if 90 <= ang <= 270:
                ref = 180
                # Arc between 180 and ang
                start_t3, end_t3 = min(ang, ref), max(ang, ref)
            else:
                # Closer to 0/360
                if ang > 270: # Q4
                    ref = 360
                    # Draw from ang to 360
                    start_t3, end_t3 = ang, 360 # 360 is effectively 0
                else: # Q1
                    ref = 0
                    start_t3, end_t3 = 0, ang
                
            arc_t3, ann_t3 = create_angle_arc(C, t3_radius, start_t3, end_t3, COLOR_L3, "θ₃", fill_color="rgba(46, 204, 64, 0.1)", text_size=16)
            fig.add_trace(arc_t3)
            if ann_t3: fig.add_annotation(ann_t3)

    else: # 4-Bar
        A, B, O4 = joints["A"], joints["B"], joints["O4"]
        
        # 0. Ground
        fig.add_trace(go.Scatter(x=[O2[0], O4[0]], y=[O2[1], O4[1]], mode='lines', line=dict(color=COLOR_GROUND, width=WIDTH_GROUND), name='Zemin'))
        
        # 1. Links (L2, L4, L3)
        fig.add_trace(go.Scatter(x=[O2[0], A[0]], y=[O2[1], A[1]], mode='lines+markers', line=dict(color=COLOR_L2, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L2), name='Krank'))
        fig.add_trace(go.Scatter(x=[B[0], O4[0]], y=[B[1], O4[1]], mode='lines+markers', line=dict(color=COLOR_L4, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L4), name='Sarkaç'))
        fig.add_trace(go.Scatter(x=[A[0], B[0]], y=[A[1], B[1]], mode='lines+markers', line=dict(color=COLOR_L3, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L3), name='Biyel'))

        # 2. Joints (Top Layer - All)
        fig.add_trace(go.Scatter(x=[O2[0], A[0], B[0], O4[0]], y=[O2[1], A[1], B[1], O4[1]], mode='markers', marker=dict(size=SIZE_JOINT, color=COLOR_JOINT_FILL, line=dict(width=3, color=COLOR_JOINT_LINE)), name='Mafsallar'))

        # ANNOTATIONS (4-Bar) - Modern & Scientific
        font_style = dict(family="Arial, sans-serif", size=14, color="white")
        
        # B Label Logic
        yshift_B = 25 if assembly_mode == -1 else -40
        
        fig.add_annotation(x=O2[0], y=O2[1], text="<b>O₂</b>", showarrow=False, yshift=-25, font=font_style)
        fig.add_annotation(x=A[0], y=A[1], text="<b>A</b>", showarrow=False, yshift=25, font=font_style)
        fig.add_annotation(x=B[0], y=B[1], text="<b>B</b>", showarrow=False, yshift=yshift_B, font=font_style)
        fig.add_annotation(x=O4[0], y=O4[1], text="<b>O₄</b>", showarrow=False, yshift=-25, font=font_style)

        # Link Labels
        if show_labels:
            fig.add_annotation(x=(O2[0]+A[0])/2, y=(O2[1]+A[1])/2, text="<b>Krank</b> (L2)", showarrow=True, arrowhead=0, ax=-30, ay=-30, font=dict(color=COLOR_L2, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_L2, borderwidth=1, borderpad=4)
            fig.add_annotation(x=(A[0]+B[0])/2, y=(A[1]+B[1])/2, text="<b>Biyel</b> (L3)", showarrow=True, arrowhead=0, ax=0, ay=-40, font=dict(color=COLOR_L3, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_L3, borderwidth=1, borderpad=4)
            fig.add_annotation(x=(B[0]+O4[0])/2, y=(B[1]+O4[1])/2, text="<b>Sarkaç</b> (L4)", showarrow=True, arrowhead=0, ax=30, ay=-30, font=dict(color=COLOR_L4, size=14, family="Arial"), bgcolor="rgba(20,20,20,0.8)", bordercolor=COLOR_L4, borderwidth=1, borderpad=4)

        if show_angles:
            # --- ANGLES (4-Bar) ---
            # Dynamic Radius
            scale_ref = min(L2, L3, L4)
            arc_radius = max(scale_ref * 0.25, 15)
            
            # 1. Theta 2 (At O2)
            theta2_deg = calc_angle_deg(O2, A)
            start_t2, end_t2 = 0, theta2_deg
            if end_t2 < 0: end_t2 += 360
            
            arc_t2, ann_t2 = create_angle_arc(O2, arc_radius, 0, end_t2, COLOR_L2, "θ₂")
            fig.add_trace(arc_t2)
            if ann_t2: fig.add_annotation(ann_t2)
            
            # 2. Theta 4 (At O4)
            theta4_deg = calc_angle_deg(O4, B)
            # Measured from Horizontal (0)
            start_t4, end_t4 = 0, theta4_deg
            if end_t4 < 0: end_t4 += 360
            
            arc_t4, ann_t4 = create_angle_arc(O4, arc_radius, 0, end_t4, COLOR_L4, "θ₄")
            fig.add_trace(arc_t4)
            if ann_t4: fig.add_annotation(ann_t4)
            
            # 3. Transmission Angle (Mu) at B
            mu_radius = arc_radius * 0.8 # Slightly smaller
            ang_BA = calc_angle_deg(B, A)
            ang_BO4 = calc_angle_deg(B, O4) # Vector B->O4
            
            # Calculate shortest arc
            diff = (ang_BA - ang_BO4) % 360
            if diff <= 180:
                 start_mu, end_mu = ang_BO4, ang_BA
            else:
                 start_mu, end_mu = ang_BA, ang_BO4
                 
            arc_mu, ann_mu = create_angle_arc(B, mu_radius, start_mu, end_mu, "#E040FB", "μ", fill_color="rgba(224, 64, 251, 0.2)")
            fig.add_trace(arc_mu)
            if ann_mu: fig.add_annotation(ann_mu)

    fig.update_layout(
        template="plotly_dark",
        xaxis=dict(scaleanchor="y", scaleratio=1, showgrid=True, gridcolor='rgba(255,255,255,0.1)', zeroline=False, showticklabels=True),
        yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)', zeroline=False, showticklabels=True),
        width=700, height=500,
        margin=dict(l=20, r=20, t=10, b=20), 
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5), 
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    # --- DRAW MOTION ARROWS ---
    if show_motion:
        # Calculate Theta 2 for alignment
        # End point of crank is A (4-bar) or B (Slider)
        crank_end = joints.get("A", joints.get("B"))
        theta2_current = calc_angle_deg(O2, crank_end)
        
        # Radius depends on L2
        motion_radius_w = L2 * 0.5 if L2 else 30
        motion_radius_a = L2 * 0.75 if L2 else 50
        
        # Omega2 (Blue/Cyan) - Position relative to Crank
        # We place it "along" the crank at an offset so it moves with it
        traces_w = create_motion_arrow(O2, motion_radius_w, omega2, "#00E5FF", "ω₂", offset_angle=theta2_current + 45)
        for t in traces_w: fig.add_trace(t)
        
        # Alpha2 (Red/Pink)
        traces_a = create_motion_arrow(O2, motion_radius_a, alpha2, "#FF4081", "α₂", offset_angle=theta2_current + 45)
        for t in traces_a: fig.add_trace(t)

    return fig

def create_animation_figure(mechanism, theta_start, L1, L2, L3, L4, omega2=1.0, alpha2=0, assembly_mode=1):
    
    # 1. Visual Steps
    # User wants Start -> Start+360 (or -360) steps based on omega2 direction
    # If omega2 > 0 (CCW), angles increase. If omega2 < 0 (CW), angles decrease.
    direction = 1 if omega2 >= 0 else -1
    
    # We always generate 360 frames for a full cycle
    # But the angle added will be + or - based on direction
    slider_steps_val = list(range(0, 361, 2)) # Step size 2 for speed/performance, total 180 frames
    
    valid_frames_data = [] 
    all_x, all_y = [], []
    
    piston_h, piston_w = 30, 60

    # Helpers for HUD
    def get_arrow(val):
        if val > 0: return "↺" 
        elif val < 0: return "↻"
        return "-"
    def get_lin_arrow(val):
        if val > 0: return "➡"
        elif val < 0: return "⬅"
        return "-"

    for step in slider_steps_val:
        # Applying direction to the step
        angle_delta = step * direction
        mech_angle = theta_start + angle_delta
        
        # Normalize angle for cleanliness if needed (though calculation handles >360)
        
        joints = None
        hud_text = ""
        
        if hasattr(mechanism, 'get_position'):
            joints = mechanism.get_position(mech_angle, assembly_mode=assembly_mode)
            
            # HUD Calculations
            if joints:
                # Basic Kinematics
                w3, w4 = mechanism.get_velocity(mech_angle, omega2, assembly_mode)
                a3, a4 = mechanism.get_acceleration(mech_angle, omega2, alpha2, assembly_mode)
                
                # Table Data Columns Construction
                # We need 3 columns: Parameter, Value, Unit
                
                if "C" in joints: # Slider Crank
                   v_p = w4 
                   a_p = a4
                   kin = mechanism.calculate_kinematics(mech_angle, omega2, alpha2, assembly_mode)
                   theta3_val = kin.get('theta3', 0)
                   
                   # --- Main Parameters Table ---
                   p_col_m = [
                       "Krank Açısı (θ₂)", 
                       "Biyel Açısı (θ₃)", "Biyel Hızı (ω₃)", "Biyel İvmesi (α₃)", 
                       "Piston Hızı (Vₚ)", "Piston İvmesi (aₚ)"
                   ]
                   v_col_m = [
                       f"{mech_angle%360:.2f}", 
                       f"{abs(theta3_val):.2f}", f"{abs(w3):.2f}", f"{abs(a3):.2f}", 
                       f"{abs(v_p):.2f}", f"{abs(a_p):.2f}"
                   ]
                   u_col_m = [
                       "°", 
                       "°", "rad/s", "rad/s²", 
                       "mm/s", "mm/s²"
                   ]

                   # --- Coordinates Table ---
                   p_col_c = ["B (x, y)", "C (x, y)"]
                   v_col_c = [
                       f"({joints['B'][0]:.2f}, {joints['B'][1]:.2f})", 
                       f"({joints['C'][0]:.2f}, {joints['C'][1]:.2f})"
                   ]
                   u_col_c = ["mm", "mm"]
                   
                else: # Four Bar
                   theta4_val = joints.get('theta4', 0)
                   mu_val = mechanism.calculate_transmission_angle(mech_angle, assembly_mode)
                   
                   # --- Main Parameters Table ---
                   p_col_m = [
                       "Krank Açısı (θ₂)", 
                       "Sarkaç Açısı (θ₄)", "Bağlama Açısı (μ)", 
                       "Biyel Hızı (ω₃)", "Biyel İvmesi (α₃)", 
                       "Sarkaç Hızı (ω₄)", "Sarkaç İvmesi (α₄)"
                   ]
                   v_col_m = [
                       f"{mech_angle%360:.2f}", 
                       f"{theta4_val:.2f}", f"{mu_val:.2f}", 
                       f"{abs(w3):.2f}", f"{abs(a3):.2f}", 
                       f"{abs(w4):.2f}", f"{abs(a4):.2f}"
                   ]
                   u_col_m = [
                       "°", 
                       "°", "°", 
                       "rad/s", "rad/s²", 
                       "rad/s", "rad/s²"
                   ]

                   # --- Coordinates Table ---
                   p_col_c = ["A (x, y)", "B (x, y)"]
                   v_col_c = [
                       f"({joints['A'][0]:.2f}, {joints['A'][1]:.2f})", 
                       f"({joints['B'][0]:.2f}, {joints['B'][1]:.2f})"
                   ]
                   u_col_c = ["mm", "mm"]
            
            if joints:
                # Store TWO separate tables
                valid_frames_data.append((step, joints, mech_angle, [p_col_m, v_col_m, u_col_m], [p_col_c, v_col_c, u_col_c]))
            
            O2 = joints["O2"]
            if "C" in joints: 
                B, C = joints["B"], joints["C"]
                all_x.extend([O2[0], B[0], C[0]-piston_w/2, C[0]+piston_w/2])
                all_y.extend([O2[1], B[1], C[1]-piston_h/2, C[1]+piston_h/2])
            else: 
                A, B, O4 = joints["A"], joints["B"], joints["O4"]
                all_x.extend([O2[0], A[0], B[0], O4[0]])
                all_y.extend([O2[1], A[1], B[1], O4[1]])


    if not all_x: return go.Figure()
    
    # Zoom/Scale Calculation
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)
    span = max(max_x - min_x, max_y - min_y) * 1.5
    cx, cy = (min_x + max_x)/2, (min_y + max_y)/2
    fixed_x = [cx - span/2, cx + span/2]
    fixed_y = [cy - span/2, cy + span/2]
    
    is_slider = ("C" in valid_frames_data[0][1]) if valid_frames_data else False
    
    initial_joints = valid_frames_data[0][1]
    initial_main_data = valid_frames_data[0][3]
    initial_coord_data = valid_frames_data[0][4]
    O2 = initial_joints["O2"]

    # Ground (Static)
    gx, gy = [], []
    ground_kwargs = dict(color=COLOR_GROUND, width=WIDTH_GROUND)
    
    if is_slider:
        gx = [-50, L2 + L3 + 50]; gy = [0, 0]
        ground_kwargs = dict(color='gray', width=4, dash='dash')
    else:
        gx = [O2[0], initial_joints["O4"][0]]; gy = [O2[1], initial_joints["O4"][1]]

    # --- FIGURE INITIALIZATION WITH SUBPLOTS ---
    # Rows=3, Cols=2.
    # Col 1 (Plot) spans 3 rows.
    # Col 2 Row 1: Spacer (Push Table 1 down)
    # Col 2 Row 2: Metrics
    # Col 2 Row 3: Coords
    fig = make_subplots(
        rows=3, cols=2, 
        column_widths=[0.65, 0.35],
        row_heights=[0.04, 0.56, 0.40], # Reduced top spacer to pull Table 1 up
        specs=[[{"type": "xy", "rowspan": 3}, None], 
               [None,                         {"type": "table"}],
               [None,                         {"type": "table"}]],
        horizontal_spacing=0.02,
        vertical_spacing=0.10,
        subplot_titles=("", "TABLO 1 : Anlık Kinematik Büyüklükler", "TABLO 2 : Mafsalların Koordinatları")
    )
    
    # Increase subplot title font size
    fig.update_annotations(font=dict(family="Segoe UI, Arial, sans-serif", size=22, color="#ECEFF1"))

    # TRACES
    # 0. Ground
    fig.add_trace(go.Scatter(x=gx, y=gy, mode='lines', line=dict(color=ground_kwargs.get('color', COLOR_GROUND), width=ground_kwargs.get('width', 4), dash=ground_kwargs.get('dash')), name='Zemin', hoverinfo='skip'), row=1, col=1)
    
    # 1. Fixed Joints
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=SIZE_JOINT, color=COLOR_JOINT_FILL, line=dict(width=3, color=COLOR_JOINT_LINE)), name='Sabit'), row=1, col=1)
    
    # 2. L2
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color=COLOR_L2, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L2), name='Krank'), row=1, col=1)
    
    # 3. L4/Piston
    if is_slider:
         fig.add_trace(go.Scatter(x=[], y=[], mode='lines', fill='toself', fillcolor=COLOR_PISTON, line=dict(color='black', width=2), name='Piston'), row=1, col=1)
    else:
         fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color=COLOR_L4, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L4), name='Sarkaç'), row=1, col=1)

    # 4. L3
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color=COLOR_L3, width=WIDTH_LINK), marker=dict(size=WIDTH_LINK, color=COLOR_L3), name='Biyel'), row=1, col=1)

    # 5. Moving Joints
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=SIZE_JOINT, color=COLOR_JOINT_FILL, line=dict(width=3, color=COLOR_JOINT_LINE)), name='Hareketli'), row=1, col=1)

    # 6. ENGINEERING TABLE (METRICS) - Row 2, Col 2
    fig.add_trace(
        go.Table(
            columnwidth=[140, 70, 50], # Wider columns for larger text
            header=dict(
                values=["<b>PARAMETRE</b>", "<b>DEĞER</b>", "<b>BİRİM</b>"],
                fill_color='#FFD740',
                align='left',
                font=dict(color='#263238', size=18, family="Segoe UI, Arial, sans-serif"),
                height=36
            ),
            cells=dict(
                values=initial_main_data,
                fill_color='#263238',
                align='left',
                font=dict(color='white', size=17, family="Segoe UI, Arial, sans-serif"),
                height=34,
                line_color='#37474F'
            )
        ),
        row=2, col=2
    )

    # 7. COORDINATES TABLE - Row 3, Col 2
    fig.add_trace(
        go.Table(
            columnwidth=[100, 120, 50],
            header=dict(
                values=["<b>MAFSAL</b>", "<b>KONUM (x,y)</b>", "<b>BİRİM</b>"],
                fill_color='#CFD8DC', # Lighter header for differentiation
                align='left',
                font=dict(color='#263238', size=18, family="Segoe UI, Arial, sans-serif"),
                height=36
            ),
            cells=dict(
                values=initial_coord_data,
                fill_color='#37474F', # Slightly lighter bg
                align='left',
                font=dict(color='white', size=17, family="Segoe UI, Arial, sans-serif"),
                height=34,
                line_color='#546E7A'
            )
        ),
        row=3, col=2
    )

    # Calculate Frames
    plotly_frames = []
    
    for i, (offset, joints, true_angle, m_data, c_data) in enumerate(valid_frames_data):
        d_fixed, d_moving = {}, {}
        d_l2, d_l3, d_l4 = {}, {}, {}
        
        O2 = joints["O2"]
        if is_slider:
            # Fixed: O2
            # Moving: B, C
            B, C = joints["B"], joints["C"]
            d_fixed = dict(x=[O2[0]], y=[O2[1]])
            d_moving = dict(x=[B[0], C[0]], y=[B[1], C[1]])
            
            d_l2 = dict(x=[O2[0], B[0]], y=[O2[1], B[1]])
            d_l3 = dict(x=[B[0], C[0]], y=[B[1], C[1]])
            
            px = [C[0] - piston_w/2, C[0] + piston_w/2, C[0] + piston_w/2, C[0] - piston_w/2, C[0] - piston_w/2]
            py = [C[1] - piston_h/2, C[1] - piston_h/2, C[1] + piston_h/2, C[1] + piston_h/2, C[1] - piston_h/2]
            d_l4 = dict(x=px, y=py)
        else:
            # Fixed: O2, O4
            # Moving: A, B
            A, B, O4 = joints["A"], joints["B"], joints["O4"]
            d_fixed = dict(x=[O2[0], O4[0]], y=[O2[1], O4[1]])
            d_moving = dict(x=[A[0], B[0]], y=[A[1], B[1]])
            
            d_l2 = dict(x=[O2[0], A[0]], y=[O2[1], A[1]])
            d_l3 = dict(x=[A[0], B[0]], y=[A[1], B[1]])
            d_l4 = dict(x=[B[0], O4[0]], y=[B[1], O4[1]])
            
        label_txt = str(offset) 
        
        # Tables Update
        d_tbl_main = dict(type='table', cells=dict(values=m_data))
        d_tbl_coord = dict(type='table', cells=dict(values=c_data))
        
        # Order: 0:G, 1:Fix, 2:L2, 3:L4, 4:L3, 5:Mov, 6:TableMain, 7:TableCoord
        plotly_frames.append(go.Frame(
            data=[d_fixed, d_l2, d_l4, d_l3, d_moving, d_tbl_main, d_tbl_coord], 
            traces=[1, 2, 3, 4, 5, 6, 7], 
            name=label_txt
        ))

    fig.frames = plotly_frames

    # Slider Steps
    slider_steps = []
    
    for i, f in enumerate(plotly_frames):
        step = dict(
            method='animate',
            args=[[f.name], dict(mode='immediate', frame=dict(duration=20, redraw=True), transition=dict(duration=0))],
            label=""  # Empty label for clean slider
        )
        slider_steps.append(step)

    fig.update_layout(
        template="plotly_dark",
        width=1200, height=800, # Set to 800px per user request
        margin=dict(l=20, r=20, t=60, b=50), 
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.3), 
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        
        # Apply axis properties only to the first subplot (xy)
        xaxis=dict(range=fixed_x, scaleanchor="y", scaleratio=1, showgrid=True, gridcolor='rgba(255,255,255,0.1)', zeroline=False, showticklabels=True),
        yaxis=dict(range=fixed_y, showgrid=True, gridcolor='rgba(255,255,255,0.1)', zeroline=False, showticklabels=True),
        
        updatemenus=[dict(
            type="buttons", 
            showactive=False, 
            bgcolor="rgba(0,0,0,0.5)", 
            y=-0.1, 
            x=0.0, 
            xanchor="left", 
            yanchor="top",
            direction="left",
            pad=dict(r=10, t=0),
            buttons=[
                dict(label="▶", method="animate", args=[None, dict(frame=dict(duration=20, redraw=True), fromcurrent=True, mode="immediate")]),
                dict(label="⏸", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=True), mode="immediate", transition=dict(duration=0))])
            ]
        )],
        sliders=[dict(
            steps=slider_steps,
            active=0,
            currentvalue={"visible": False}, 
            pad=dict(t=0, b=0), 
            bgcolor="rgba(0,0,0,0.5)", font=dict(color="white"),
            len=0.5, x=0.1,
            y=-0.1, 
            minorticklen=0, ticklen=0, 
        )]
    )

    if plotly_frames:
        # Initialize with first frame data to match
        # Data List in Frame: [d_fixed, d_l2, d_l4, d_l3, d_moving]
        # Trace Index Map:    [1,       2,    3,    4,    5]
        first_frame_data = plotly_frames[0].data
        
        # 1:Fixed
        fig.data[1].update(first_frame_data[0])
        # 2:L2
        fig.data[2].update(first_frame_data[1]) 
        # 3:L4
        fig.data[3].update(first_frame_data[2])
        # 4:L3
        fig.data[4].update(first_frame_data[3])
        # 5:Moving
        fig.data[5].update(first_frame_data[4])

    return fig

def plot_kinematic_curves(theta2_range, omega3_list, omega4_list, alpha3_list, alpha4_list, mech_type="Dört Çubuk Mekanizması"):
    
    # Determined Titles based on Type
    if mech_type == "Dört Çubuk Mekanizması":
        title_v_left = "<b>Sarkaç Açısal Hızı</b> (ω₄) [rad/s]"
        title_a_left = "<b>Sarkaç Açısal İvmesi</b> (α₄) [rad/s²]"
        lbl_v_out = "Sarkaç Açısal Hızı (ω4)"
        lbl_a_out = "Sarkaç Açısal İvmesi (α4)"
    else:
        title_v_left = "<b>Piston Hızı</b> (Vₚ) [mm/s]"
        title_a_left = "<b>Piston İvmesi</b> (aₚ) [mm/s²]"
        lbl_v_out = "Piston Hızı (VP)"
        lbl_a_out = "Piston İvmesi (aP)"

    title_v_right = "<b>Biyel Açısal Hızı</b> (ω₃) [rad/s]"
    title_a_right = "<b>Biyel Açısal İvmesi</b> (α₃) [rad/s²]"

    # Velocity
    fig_vel = make_subplots(specs=[[{"secondary_y": True}]])
    fig_vel.add_trace(go.Scatter(x=theta2_range, y=omega4_list, name=lbl_v_out, line=dict(color=COLOR_L4, width=3)), secondary_y=False)
    fig_vel.add_trace(go.Scatter(x=theta2_range, y=omega3_list, name="Biyel Açısal Hızı (ω3)", line=dict(color=COLOR_L3, width=3)), secondary_y=True)
    fig_vel.update_layout(title="<b>Hız Analizi</b>", template="plotly_dark", legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center"), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
    
    fig_vel.update_xaxes(title_text="<b>Giriş Açısı</b> (θ₂) [Derece]", color="white")
    fig_vel.update_yaxes(title_text=title_v_left, color="white", secondary_y=False)
    fig_vel.update_yaxes(title_text=title_v_right, color="white", secondary_y=True)

    # Acceleration
    fig_acc = make_subplots(specs=[[{"secondary_y": True}]])
    fig_acc.add_trace(go.Scatter(x=theta2_range, y=alpha4_list, name=lbl_a_out, line=dict(color=COLOR_L4, width=3)), secondary_y=False)
    fig_acc.add_trace(go.Scatter(x=theta2_range, y=alpha3_list, name="Biyel Açısal İvmesi (α3)", line=dict(color=COLOR_L3, width=3)), secondary_y=True)
    fig_acc.update_layout(title="<b>İvme Analizi</b>", template="plotly_dark", legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center"), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
    
    fig_acc.update_xaxes(title_text="<b>Giriş Açısı</b> (θ₂) [Derece]", color="white")
    fig_acc.update_yaxes(title_text=title_a_left, color="white", secondary_y=False)
    fig_acc.update_yaxes(title_text=title_a_right, color="white", secondary_y=True)

    return fig_vel, fig_acc

def plot_transmission_angle(theta2_range, mu_list):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=theta2_range, y=mu_list, name="Mu", line=dict(color='#ab47bc', width=3)))
    fig.add_shape(type="line", x0=min(theta2_range), y0=45, x1=max(theta2_range), y1=45, line=dict(color="red", dash="dash"))
    fig.add_shape(type="line", x0=min(theta2_range), y0=135, x1=max(theta2_range), y1=135, line=dict(color="red", dash="dash"))
    fig.update_layout(
        title="<b>Bağlama Açısı</b>", 
        xaxis_title="<b>Giriş Açısı</b> (θ₂) [Derece]", 
        yaxis_title="<b>Bağlama Açısı</b> (μ) [Derece]", 
        template="plotly_dark", 
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color="white")
    )
    return fig
