import numpy as np

class FourBarLinkage:
    def __init__(self, L1, L2, L3, L4):
        self.L1 = L1 # Fixed, Ground
        self.L2 = L2 # Crank
        self.L3 = L3 # Coupler
        self.L4 = L4 # Rocker
        
    def check_grashof(self):
        links = sorted([self.L1, self.L2, self.L3, self.L4])
        s, l, p, q = links[0], links[3], links[1], links[2]
        if s + l <= p + q:
            return "Grashof (Döner)"
        else:
             return "Non-Grashof (Dönmez/Sallanır)"

    def get_position(self, theta2_deg, assembly_mode=1):
        """
        Calculates joint positions A and B.
        assembly_mode: +1 for Standard/Up, -1 for Crossed/Down
        Returns dict with O2, A, B, O4, theta3, theta4.
        """
        theta2 = np.radians(theta2_deg)
        
        # O2 at origin
        O2 = (0, 0)
        O4 = (self.L1, 0)
        
        # Point A (Crank Tip)
        Ax = self.L2 * np.cos(theta2)
        Ay = self.L2 * np.sin(theta2)
        A = (Ax, Ay)
        
        # Point B
        dx = O4[0] - Ax
        dy = O4[1] - Ay
        d_sq = dx**2 + dy**2
        d = np.sqrt(d_sq)
        
        if d > self.L3 + self.L4 or d < abs(self.L3 - self.L4) or d == 0:
            return None
            
        a = (self.L3**2 - self.L4**2 + d**2) / (2 * d)
        h = np.sqrt(max(0, self.L3**2 - a**2))
        
        x2 = Ax + a * (O4[0] - Ax) / d
        y2 = Ay + a * (O4[1] - Ay) / d
        
        # Use assembly_mode to flip the triangle height direction
        # h needs to be multiplied by assembly_mode
        # B calculation involves +/- linear combination perpendicular to d line
        
        Bx = x2 + (assembly_mode * h) * (O4[1] - Ay) / d
        By = y2 - (assembly_mode * h) * (O4[0] - Ax) / d
        B = (Bx, By)
        
        theta3 = np.degrees(np.arctan2(By - Ay, Bx - Ax))
        theta4 = np.degrees(np.arctan2(By, Bx - self.L1))

        return {
            "O2": O2, "A": A, "B": B, "O4": O4,
            "theta3": theta3, "theta4": theta4
        }
        
    def get_velocity(self, theta2_deg, omega2, assembly_mode=1):
        pos = self.get_position(theta2_deg, assembly_mode)
        if not pos: return None, None
        
        t2 = np.radians(theta2_deg)
        t3 = np.radians(pos['theta3'])
        t4 = np.radians(pos['theta4'])
        
        denom = np.sin(t3 - t4)
        if abs(denom) < 1e-5: return 0, 0
        
        w3 = omega2 * (self.L2 * np.sin(t4 - t2)) / (self.L3 * denom)
        w4 = omega2 * (self.L2 * np.sin(t3 - t2)) / (self.L4 * denom)
        return w3, w4

    def get_acceleration(self, theta2_deg, omega2, alpha2, assembly_mode=1):
        pos = self.get_position(theta2_deg, assembly_mode)
        if not pos: return None, None
        
        w3, w4 = self.get_velocity(theta2_deg, omega2, assembly_mode)
        if w3 is None: return None, None
        
        t2 = np.radians(theta2_deg)
        t3 = np.radians(pos['theta3'])
        t4 = np.radians(pos['theta4'])
        
        A = -self.L2 * alpha2 * np.sin(t2) - self.L2 * omega2**2 * np.cos(t2) - self.L3 * w3**2 * np.cos(t3) + self.L4 * w4**2 * np.cos(t4)
        B = self.L2 * alpha2 * np.cos(t2) - self.L2 * omega2**2 * np.sin(t2) - self.L3 * w3**2 * np.sin(t3) + self.L4 * w4**2 * np.sin(t4)
        
        det = self.L3 * self.L4 * np.sin(t4 - t3)
        if abs(det) < 1e-5: return 0, 0
        
        alpha3 = (A * (-self.L4 * np.cos(t4)) - B * (self.L4 * np.sin(t4))) / det
        alpha4 = ((-self.L3 * np.sin(t3)) * B - (self.L3 * np.cos(t3)) * A) / det
        
        return alpha3, alpha4

    def calculate_transmission_angle(self, theta2, assembly_mode=1):
        pos = self.get_position(theta2, assembly_mode)
        if not pos: return None
        t3, t4 = pos['theta3'], pos['theta4']
        angle = abs(t3 - t4)
        while angle > 180: angle -= 360
        while angle < -180: angle += 360
        return abs(angle)


class SliderCrankMechanism:
    def __init__(self, r, l, e):
        self.r = r 
        self.l = l 
        self.e = e 
        
    def get_position(self, theta2_deg, assembly_mode=1):
        # Slider crank usually has 2 solutions for theta3 if offset is used
        # Standard analytical method:
        # B = (r cos t2, r sin t2)
        # (Cx - Bx)^2 + (Cy - By)^2 = l^2
        # Cy = e
        # (Cx - Bx)^2 = l^2 - (e - By)^2
        # Cx = Bx +/- sqrt(...)
        # The +/- corresponds to assembly mode!
        # Standard is usually + (Slider to the right)
        
        theta2 = np.radians(theta2_deg)
        O2 = (0, 0)
        
        Bx = self.r * np.cos(theta2)
        By = self.r * np.sin(theta2)
        B = (Bx, By)
        
        term = self.l**2 - (self.e - By)**2
        if term < 0: return None
        
        # Apply assembly mode here for Cx
        Cx = Bx + assembly_mode * np.sqrt(term)
        Cy = self.e
        C = (Cx, Cy)

        theta3 = np.degrees(np.arctan2(Cy - By, Cx - Bx))
        return {
            "O2": O2, "B": B, "C": C,
            "theta3": theta3, "v_piston": 0, "a_piston": 0
        }

    def get_velocity(self, theta2_deg, omega2, assembly_mode=1):
        pos = self.get_position(theta2_deg, assembly_mode)
        if not pos: return None, None
        
        theta2 = np.radians(theta2_deg)
        theta3 = np.radians(pos['theta3'])
        
        if abs(np.cos(theta3)) < 1e-4: return 0, 0
        
        w3 = -(self.r * omega2 * np.cos(theta2)) / (self.l * np.cos(theta3))
        v_piston = -self.r * omega2 * np.sin(theta2) - self.l * w3 * np.sin(theta3)
        return w3, v_piston
        
    def get_acceleration(self, theta2_deg, omega2, alpha2, assembly_mode=1):
        pos = self.get_position(theta2_deg, assembly_mode)
        if not pos: return None, None
        
        theta2 = np.radians(theta2_deg)
        theta3 = np.radians(pos['theta3'])
        w3, vp = self.get_velocity(theta2_deg, omega2, assembly_mode)
        
        if abs(np.cos(theta3)) < 1e-4: return 0, 0

        term1 = self.r * omega2**2 * np.sin(theta2)
        term2 = self.l * w3**2 * np.sin(theta3)
        term3 = self.r * alpha2 * np.cos(theta2)
        
        alpha3 = (term1 + term2 - term3) / (self.l * np.cos(theta3))
        
        a_piston = -self.r * alpha2 * np.sin(theta2) - \
                   self.r * omega2**2 * np.cos(theta2) - \
                   self.l * alpha3 * np.sin(theta3) - \
                   self.l * w3**2 * np.cos(theta3)
                   
        return alpha3, a_piston

    def calculate_kinematics(self, theta2, omega2, alpha2, assembly_mode=1):
        p = self.get_position(theta2, assembly_mode)
        if not p: return None
        w3, vp = self.get_velocity(theta2, omega2, assembly_mode)
        a3, ap = self.get_acceleration(theta2, omega2, alpha2, assembly_mode)
        return {
            "theta3": p['theta3'],
            "omega3": w3, "v_piston": vp,
            "alpha3": a3, "a_piston": ap
        }

def analyze_cycle(mechanism, mech_type, omega2, alpha2, assembly_mode=1):
    theta_range = np.linspace(0, 360, 361) # 0 to 360
    
    # Lists to store timeseries
    w3_l, out_v_l = [], []
    a3_l, out_a_l = [], []
    mu_l = []
    
    for t in theta_range:
        if mech_type == "Dört Çubuk Mekanizması":
            w3, w4 = mechanism.get_velocity(t, omega2, assembly_mode)
            a3, a4 = mechanism.get_acceleration(t, omega2, alpha2, assembly_mode)
            mu = mechanism.calculate_transmission_angle(t, assembly_mode)
            
            # Helper to append None or val
            w3_l.append(w3 if w3 is not None else np.nan)
            out_v_l.append(w4 if w4 is not None else np.nan)
            a3_l.append(a3 if a3 is not None else np.nan)
            out_a_l.append(a4 if a4 is not None else np.nan)
            mu_l.append(mu if mu is not None else np.nan)
                 
        else: # Slider Crank
            w3, vp = mechanism.get_velocity(t, omega2, assembly_mode)
            a3, ap = mechanism.get_acceleration(t, omega2, alpha2, assembly_mode)
            
            w3_l.append(w3 if w3 is not None else np.nan)
            out_v_l.append(vp if vp is not None else np.nan)
            a3_l.append(a3 if a3 is not None else np.nan)
            out_a_l.append(ap if ap is not None else np.nan)
            mu_l.append(np.nan) 
                 
    # Convert to arrays for easy stats
    w3_arr = np.array(w3_l, dtype=float)
    out_v_arr = np.array(out_v_l, dtype=float)
    a3_arr = np.array(a3_l, dtype=float)
    out_a_arr = np.array(out_a_l, dtype=float)
    mu_arr = np.array(mu_l, dtype=float)
    
    # Helper index finder
    def get_max_info(arr):
        if np.all(np.isnan(arr)): return 0, 0
        idx = np.nanargmax(np.abs(arr)) # Index of max absolute interaction
        return arr[idx], theta_range[idx]

    def get_min_info(arr): # For Mu min
        if np.all(np.isnan(arr)): return 0, 0
        idx = np.nanargmin(arr)
        return arr[idx], theta_range[idx]
        
    def get_abs_max_info(arr): 
        if np.all(np.isnan(arr)): return 0, 0
        idx = np.nanargmax(arr)
        return arr[idx], theta_range[idx]

    # Calculate Stats
    max_w3, max_w3_ang = get_max_info(w3_arr)
    max_out_v, max_out_v_ang = get_max_info(out_v_arr)
    max_a3, max_a3_ang = get_max_info(a3_arr)
    max_out_a, max_out_a_ang = get_max_info(out_a_arr)
    
    min_mu, min_mu_ang = get_min_info(mu_arr)
    max_mu, max_mu_ang = get_abs_max_info(mu_arr)

    stats = {
        # Common
        "max_w3": max_w3,
        "max_w3_angle": max_w3_ang,
        "max_alpha3": max_a3,
        "max_alpha3_angle": max_a3_ang,
        
        # Output V/A (Aliased)
        "max_w4": max_out_v, 
        "max_w4_angle": max_out_v_ang,
        "max_v_piston": max_out_v,
        "max_v_piston_angle": max_out_v_ang,
        
        "max_alpha4": max_out_a, 
        "max_alpha4_angle": max_out_a_ang,
        "max_a4": max_out_a, 
        "max_a4_angle": max_out_a_ang,
        "max_a_piston": max_out_a,
        "max_a_piston_angle": max_out_a_ang,
        
        # Transmission Angle
        "min_mu": min_mu,
        "min_mu_angle": min_mu_ang,
        "max_mu": max_mu,
        "max_mu_angle": max_mu_ang
    }
    
    w3_l = [None if np.isnan(x) else x for x in w3_l]
    out_v_l = [None if np.isnan(x) else x for x in out_v_l]
    a3_l = [None if np.isnan(x) else x for x in a3_l]
    out_a_l = [None if np.isnan(x) else x for x in out_a_l]
    mu_l = [None if np.isnan(x) else x for x in mu_l]

    data = {
        "theta2": theta_range,
        "omega3": w3_l,
        "output_vel": out_v_l,
        "alpha3": a3_l,
        "output_acc": out_a_l,
        "mu": mu_l
    }
    
    return stats, data
