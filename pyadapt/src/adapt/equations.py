import math

   # def f_x(m, a, f_xact, f_afo):
    #     result = 0
    #     if (m != None and a != None and f_xact != None and f_afo != None):
    #         result = ((m * a) + (f_xact - f_afo)) / 2.0
    #     elif (f_xact != None and f_afo != None):
    #                 result = f_xact - f_afo
    #     elif (f_xact != None and f_afo != None):
    #         result = f_xact - f_afo
    #     return 

class initial_position_equations:
    def f_xAct(f_act, alpha):
        return f_act * math.cos(math.radians(alpha - 45))

    # should be 0
    def check_F_x(f_act, alpha, f_afo):
        return initial_position_equations.f_xAct(f_act, alpha) - f_afo

    def f_yact(f_act, alpha):
        return f_act * math.sin(math.radians(90 - alpha))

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
    def f_x(f_act, f_afo, alpha):
        return final_position_equations.f_xAct(f_act, alpha) - final_position_equations.f_xAfo(f_afo, alpha)

    def f_yAct(f_act, alpha):
        return f_act * math.sin(math.radians(90 - alpha))

    def f_yAfo(f_afo, alpha):
        return f_afo * math.sin(math.radians(90 - alpha))

    # should be 0
    def f_y(f_act, alpha, f_afo, f_g, f_clamp, f_foot):
        f_yAct = final_position_equations.f_yAct(f_act, alpha)
        f_yAfo = final_position_equations.f_yAfo(f_afo, alpha)
        return -1 * f_yAct + f_yAfo - f_g - f_clamp + f_foot
    
    def m_actuator(L, d, f_xAct, f_yAct):
        return (L - d) * f_xAct + (L - d) * f_yAct

    def m_ankle(d, f_xAct, f_yAct):
        return (-1 * ((d * f_xAct) + (d * f_yAct)))

    def mg_2(l_afo, mg):
        return (l_afo/2) * mg

    def mg_1(l_afo, mg):
        return -1 * (l_afo/2) * mg