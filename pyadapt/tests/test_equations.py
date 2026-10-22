import math
import unittest

from adapt.equations import final_position_equations, initial_position_equations


class InitialPositionEquationsTests(unittest.TestCase):
    def test_force_components_use_degrees(self):
        self.assertAlmostEqual(initial_position_equations.f_xAct(10, 45), 10)
        self.assertAlmostEqual(initial_position_equations.f_yact(10, 0), 10)
        self.assertAlmostEqual(initial_position_equations.f_yact(10, 90), 0)
        self.assertAlmostEqual(
            initial_position_equations.f_yact(10, 45),
            10 / math.sqrt(2),
        )

    def test_vertical_force_balance(self):
        result = initial_position_equations.f_y(
            f_act=10,
            alpha=0,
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
        self.assertAlmostEqual(final_position_equations.f_yAct(8, 0), 8)
        self.assertAlmostEqual(final_position_equations.f_yAfo(5, 90), 0)

    def test_force_residuals_are_zero_for_balanced_inputs(self):
        self.assertAlmostEqual(final_position_equations.f_x(10, 10, 30), 0)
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

    def test_moment_and_gravity_terms(self):
        self.assertAlmostEqual(
            final_position_equations.m_actuator(0.4, 0.1, 2, 3),
            1.5,
        )
        self.assertAlmostEqual(
            final_position_equations.m_ankle(0.1, 2, 3),
            -0.5,
        )
        self.assertAlmostEqual(final_position_equations.mg_2(0.4, 10), 2)
        self.assertAlmostEqual(final_position_equations.mg_1(0.4, 10), -2)


if __name__ == "__main__":
    unittest.main()
