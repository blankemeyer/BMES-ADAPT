import math

class initial_position_equations:
    def f_xAct(f_act, alpha):
        return f_act * math.cos(math.radians(alpha - 45))

    # should be 0
    def check_F_x(f_act, alpha, f_afo):
        return initial_position_equations.f_xAct(f_act, alpha) - f_afo

    def f_yact(f_act, alpha):
        return f_act * math.sin(math.radians(alpha - 45))

    def f_y(f_act, alpha, f_g, f_clamp, f_foot):
        return - initial_position_equations.f_yact(f_act, alpha) - f_g - f_clamp + f_foot

    def M_afo(L_afo, F_afo):
        return L_afo * F_afo

    def M_ankle(L, F_xact):
        return - (L * F_xact)

    # should be 0
    def check_M(L_afo, F_afo, L, F_xact):
        return initial_position_equations.M_afo(L_afo, F_afo) + initial_position_equations.M_ankle(L, F_xact)

class final_position_equations:
    def f_xAct(f_act, alpha):
        return f_act * math.cos(math.radians(alpha - 45))

    def f_xAfo(f_afo, alpha):
        return f_afo * math.cos(math.radians(alpha - 45))

    # should be 0
    @staticmethod
    def f_x(f_act, f_afo):
        # The actuator and AFO forces are collinear and opposite in the FBD,
        # so equilibrium along their shared line requires equal magnitudes.
        return f_act - f_afo

    def f_yAct(f_act, alpha):
        return f_act * math.sin(math.radians(alpha - 45))

    def f_yAfo(f_afo, alpha):
        return f_afo * math.sin(math.radians(alpha - 45))

    # should be 0
    def f_y(f_act, alpha, f_afo, f_g, f_clamp, f_foot):
        f_yAct = final_position_equations.f_yAct(f_act, alpha)
        f_yAfo = final_position_equations.f_yAfo(f_afo, alpha)
        return -1 * f_yAct + f_yAfo - f_g - f_clamp + f_foot

    # Moment equation
    def moment(r_x, r_y, f_x, f_y):
        return r_x * f_y - r_y * f_x

    # Moment of the actuator force about the ankle. d is the distance from the
    # ankle to the actuator along the tibia; tibia_angle is the tibia's tilt
    # from vertical (degrees). f_yAct acts downward, hence -f_yAct.
    # At tibia_angle = 0 this reduces to the initial M_ankle = -(d * f_xAct).
    def m_ankle(d, tibia_angle, f_xAct, f_yAct):
        r_x = d * math.sin(math.radians(tibia_angle))
        r_y = d * math.cos(math.radians(tibia_angle))
        return final_position_equations.moment(r_x, r_y, f_xAct, -f_yAct)

    # Non AI
    # AFO weight acts at its center of mass (l_afo / 2 along the AFO)
    def m_gravity(l_afo, mg, afo_angle):
        r_x = (l_afo / 2) * math.cos(math.radians(afo_angle))
        r_y = (l_afo / 2) * math.sin(math.radians(afo_angle))
        return final_position_equations.moment(r_x, r_y, 0, -mg)
