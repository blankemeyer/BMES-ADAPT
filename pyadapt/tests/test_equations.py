import math
import unittest

from adapt.equations import final_position_equations, initial_position_equations


class InitialPositionEquationsTests(unittest.TestCase):
    def test_force_components_use_degrees(self):
        self.assertAlmostEqual(initial_position_equations.f_xAct(10, 45), 10)
        self.assertAlmostEqual(initial_position_equations.f_yact(10, 135), 10)
        self.assertAlmostEqual(initial_position_equations.f_yact(10, 45), 0)
        self.assertAlmostEqual(
            initial_position_equations.f_yact(10, 90),
            10 / math.sqrt(2),
        )

    def test_force_components_preserve_magnitude(self):
        for alpha in (0, 30, 45, 60, 90, 135):
            f_x = initial_position_equations.f_xAct(10, alpha)
            f_y = initial_position_equations.f_yact(10, alpha)
            self.assertAlmostEqual(math.hypot(f_x, f_y), 10)

    def test_vertical_force_balance(self):
        result = initial_position_equations.f_y(
            f_act=10,
            alpha=135,
            f_g=3,
            f_clamp=2,
            f_foot=15,
        )
        self.assertAlmostEqual(result, 0)

    def test_moment_balance_residual_is_zero(self):
        result = initial_position_equations.check_M(
            L_afo=0.2,
            F_afo=10,
            L=0.2,
            F_xact=10,
        )
        self.assertAlmostEqual(result, 0)


class FinalPositionEquationsTests(unittest.TestCase):
    def test_force_components_use_degrees(self):
        self.assertAlmostEqual(final_position_equations.f_xAct(8, 45), 8)
        self.assertAlmostEqual(final_position_equations.f_xAfo(5, 45), 5)
        self.assertAlmostEqual(final_position_equations.f_yAct(8, 135), 8)
        self.assertAlmostEqual(final_position_equations.f_yAfo(5, 45), 0)

    def test_force_components_preserve_magnitude(self):
        for alpha in (0, 30, 45, 60, 90, 135):
            act = math.hypot(final_position_equations.f_xAct(8, alpha),
                             final_position_equations.f_yAct(8, alpha))
            afo = math.hypot(final_position_equations.f_xAfo(5, alpha),
                             final_position_equations.f_yAfo(5, alpha))
            self.assertAlmostEqual(act, 8)
            self.assertAlmostEqual(afo, 5)

    def test_force_residuals_are_zero_for_balanced_inputs(self):
        self.assertAlmostEqual(final_position_equations.f_x(10, 10), 0)
        self.assertAlmostEqual(
            final_position_equations.f_y(
                f_act=10,
                alpha=0,
                f_afo=10,
                f_g=3,
                f_clamp=2,
                f_foot=5,
            ),
            0,
        )

    def test_collinear_force_equilibrium_checks_magnitude_difference(self):
        self.assertAlmostEqual(final_position_equations.f_x(10, 10), 0)
        self.assertAlmostEqual(final_position_equations.f_x(10, 8), 2)

    def test_moment_and_gravity_terms(self):
        self.assertAlmostEqual(
            final_position_equations.moment(0.4, 0.1, 2, 3),
            1.0,
        )
        # vertical tibia: matches the initial-position M_ankle = -(d * f_xAct)
        self.assertAlmostEqual(final_position_equations.m_ankle(0.1, 0, 2, 3), -0.2)
        # tibia tilted 90 degrees: only the downward force has a lever arm
        self.assertAlmostEqual(final_position_equations.m_ankle(0.1, 90, 2, 3), -0.3)
        # horizontal AFO: full lever arm, clockwise (negative)
        self.assertAlmostEqual(final_position_equations.m_gravity(0.4, 10, 0), -2)
        # vertical AFO: weight passes through the pivot, no moment
        self.assertAlmostEqual(final_position_equations.m_gravity(0.4, 10, 90), 0)
        # 60 degrees: lever arm shrinks to cos(60) = 0.5
        self.assertAlmostEqual(final_position_equations.m_gravity(0.4, 10, 60), -1)

if __name__ == "__main__":
    unittest.main()
