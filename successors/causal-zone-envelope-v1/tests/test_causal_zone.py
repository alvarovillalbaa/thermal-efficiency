"""T2 authored analytic fixtures only; never reads the registered six cases."""

from copy import deepcopy
from decimal import Context, Decimal, Inexact, ROUND_UP, localcontext
from fractions import Fraction
import unittest
from unittest.mock import patch

import causal_zone as model


def authored(n=1, outdoor="10", gains="1", wo="0", wg="0", checkpoints=None):
    card = deepcopy(model.DEFAULT_CARD)
    card["checkpoint_indices"] = checkpoints or [n]
    forcing = {"case_id": "authored-only", "rows": [
        {"index": k, "outdoor_c": outdoor, "internal_kw": gains,
         "outdoor_halfwidth_K": wo, "internal_halfwidth_kw": wg} for k in range(n)]}
    return card, forcing


class CausalZoneTests(unittest.TestCase):
    def test_positive_exp_taylor_contains_independent_110_digit_exp(self):
        low, high = model.exp_multiplier_bounds(model.DEFAULT_CARD)
        with localcontext(Context(prec=110)):
            reference = Fraction(Decimal(".01").exp())
        self.assertLess(low, reference)
        self.assertGreater(high, reference)
        self.assertLess(high - low, Fraction(1, 10 ** 78))

    def test_auxiliary_gap_and_exact_heat_projection_boundaries(self):
        p = model._physical(model.DEFAULT_CARD)
        o = Fraction(10)
        self.assertIsNone(model._qmax(p, o, Fraction(".019")))
        self.assertEqual(model._qmax(p, o, Fraction(".02")), 0)
        self.assertEqual(model._qmax(p, o, Fraction(".22")), 0)
        self.assertEqual(model._qmax(p, o, Fraction(".23")), Fraction(".034"))
        threshold = Fraction(".22") + 16 / Fraction("3.4")
        self.assertEqual(model._qmax(p, o, threshold), 16)
        self.assertEqual(model._qmax(p, o, Fraction(13)), 22)
        self.assertLess(Fraction(22) / Fraction("20.9"), Fraction(2))

    def test_cop_interpolation_monotone_through_knot(self):
        p = model._physical(model.DEFAULT_CARD)
        self.assertEqual(model._cop(p, Fraction(10)), Fraction("3.4"))
        self.assertLess(model._cop(p, Fraction(9)), model._cop(p, Fraction(10)))
        self.assertLess(model._cop(p, Fraction(10)), model._cop(p, Fraction(11)))

    def test_predecessor_encloses_independent_formula(self):
        p = model._physical(model.DEFAULT_CARD)
        bounds = tuple(Fraction(v) for v in ("5", "7", ".4", ".8"))
        target = tuple(Fraction(v) for v in ("19.7", "20.1"))
        e = model.exp_multiplier_bounds(model.DEFAULT_CARD)
        inner = model._predecessor(target, bounds, Fraction(1), p, e, True)
        outer = model._predecessor(target, bounds, Fraction(1), p, e, False)
        with localcontext(Context(prec=110)):
            exponent = Decimal(".01").exp()
            maximum = Decimal("3.15") * Decimal(".78")
            cold = Decimal(5) + (Decimal(".4") + maximum) / Decimal(".2")
            warm = Decimal(7) + Decimal(".8") / Decimal(".2")
            lower = Fraction(cold + exponent * (Decimal("19.7") - cold))
            upper = Fraction(warm + exponent * (Decimal("20.1") - warm))
        self.assertLessEqual(outer[0], lower)
        self.assertGreaterEqual(inner[0], lower)
        self.assertLessEqual(inner[1], upper)
        self.assertGreaterEqual(outer[1], upper)

    def test_revealed_forcing_allows_distinct_current_commands(self):
        card, forcing = authored(wo="1", wg=".2")
        result = model.kernel(card, forcing, "13")
        self.assertEqual(result["status"], "certified_feasible")
        next_set = {"interval": ["20", "20"], "event_cap_kw": "13"}
        low = model.policy_command(card, forcing, 0, "20", "9", ".8", next_set)
        high = model.policy_command(card, forcing, 0, "20", "11", "1.2", next_set)
        self.assertEqual(low["status"], "finite_supported")
        self.assertEqual(high["status"], "finite_supported")
        self.assertEqual(Fraction(low["heat_kw"]), Fraction("1.4"))
        self.assertEqual(Fraction(high["heat_kw"]), Fraction(".6"))

    def test_inner_subset_outer_and_both_deadline_checkpoints(self):
        card, forcing = authored(192, "15", "1", checkpoints=[176, 192])
        result = model.kernel(card, forcing, ".02")
        self.assertEqual(len(result["inner"]), 193)
        self.assertEqual(result["status"], "certified_feasible")
        for inner, outer in zip(result["inner"], result["outer"]):
            self.assertIsNotNone(inner)
            self.assertLessEqual(Fraction(outer[0]), Fraction(inner[0]))
            self.assertLessEqual(Fraction(inner[1]), Fraction(outer[1]))
        self.assertEqual(result["inner"][176], ["20", "20"])
        self.assertEqual(result["inner"][192], ["20", "20"])

    def test_saturated_heating_cannot_repair_passive_overheat(self):
        card, forcing = authored(outdoor="30", gains="1")
        result = model.minimum_cap(card, forcing)
        self.assertEqual(result["status"], "full_cap_infeasible")
        self.assertEqual(len(result["cap_tests"]), 1)
        self.assertIsNone(result["capped_kernel"])

    def test_numerical_overlap_is_unresolved_not_infeasible(self):
        card, forcing = authored()
        with patch.object(model, "EVENT_INDICES", frozenset({0})), patch.object(model, "exp_multiplier_bounds", return_value=[Fraction(1), Fraction(2)]):
            result = model.kernel(card, forcing, ".22")
        self.assertEqual(result["status"], "numerically_unresolved")
        self.assertFalse(result["initial"]["inside_inner"])
        self.assertTrue(result["initial"]["inside_outer"])

    def test_bracket_contains_independent_one_step_cap_threshold(self):
        card, forcing = authored(outdoor="0", gains=".5")
        with patch.object(model, "EVENT_INDICES", frozenset({0})):
            result = model.minimum_cap(card, forcing)
        threshold = Fraction(".22") + Fraction("3.5") / Fraction("2.9")
        self.assertEqual(result["status"], "certified_bracket")
        lower, upper = Fraction(result["cap_lower_kw"]), Fraction(result["cap_upper_kw"])
        self.assertLess(lower, threshold)
        self.assertGreaterEqual(upper, threshold)
        self.assertLessEqual(upper - lower, Fraction(".0001"))
        self.assertFalse(result["lower_kernel"]["initial"]["inside_outer"])
        self.assertTrue(result["capped_kernel"]["initial"]["inside_inner"])

    def test_policy_projects_into_current_reachable_set(self):
        card, forcing = authored()
        with patch.object(model, "EVENT_INDICES", frozenset({0})):
            result = model.policy_command(card, forcing, 0, "20", "10", "1",
                {"interval": ["19.5", "20.5"], "event_cap_kw": ".02"})
        self.assertEqual(result["status"], "finite_supported")
        self.assertEqual(result["heat_kw"], "0")
        self.assertLess(Fraction(result["temperature_after_c"]), 20)

    def test_structural_zero_uses_standby_without_temperature_snapping(self):
        card, forcing = authored(outdoor="15", gains="1")
        result = model.policy_command(card, forcing, 0, "20", "15", "1",
            {"interval": ["20", "20"], "event_cap_kw": "13"})
        self.assertEqual(result["status"], "finite_supported")
        self.assertEqual(result["heat_kw"], "0")
        self.assertEqual(Fraction(result["electrical_kw"]), Fraction(".02"))
        self.assertEqual(result["temperature_after_c"], "20")

    def test_genuine_tiny_positive_heat_keeps_active_auxiliaries(self):
        gains = "0." + "9" * 60
        card, forcing = authored(outdoor="15", gains=gains)
        result = model.policy_command(card, forcing, 0, "20", "15", gains,
            {"interval": ["20", "20"], "event_cap_kw": "13"})
        self.assertEqual(result["status"], "finite_supported")
        self.assertGreater(Fraction(result["heat_kw"]), 0)
        self.assertEqual(Fraction(result["auxiliary_kw"]), Fraction(".22"))

    def test_ambiguous_heat_sign_refuses_without_deadband(self):
        card, forcing = authored()
        with patch.object(model, "exp_multiplier_bounds", return_value=[Fraction("1.01"), Fraction("1.02")]):
            result = model.policy_command(card, forcing, 0, "20.075", "10", "1",
                {"interval": ["19.5", "20.5"], "event_cap_kw": "13"})
        self.assertEqual(result["status"], "finite_unresolved")
        self.assertIn("sign ambiguous", result["reason"])

    def test_rollout_carries_actual_states_and_energy(self):
        card, forcing = authored(4, "15", "1", checkpoints=[2, 4])
        solution = model.minimum_cap(card, forcing)
        for arm in ("capped", "uncapped"):
            result = model.rollout(card, forcing, solution, "center", arm)
            self.assertEqual(result["status"], "finite_supported")
            self.assertEqual(len(result["trace"]), 4)
            self.assertEqual(result["summary"]["final_temperature_c"], "20")
            self.assertEqual(Fraction(result["summary"]["electrical_kwh"]), Fraction(".02"))
            self.assertFalse(result["summary"]["exact_mathematical_terminal_claim"])
            for previous, current in zip(result["trace"], result["trace"][1:]):
                self.assertEqual(previous["temperature_after_c"], current["temperature_before_c"])
                self.assertEqual(previous["next_temperature_interval_c"], current["temperature_before_interval_c"])

    def test_finite_support_carries_prior_numerical_enclosure(self):
        card, forcing = authored()
        p, rows = model._inputs(card, forcing)
        interval = (Fraction(20) - Fraction(1, 10 ** 50), Fraction(20) + Fraction(1, 10 ** 50))
        result = model._command(p, rows[0], 0, Fraction(20), Fraction(10), Fraction(1),
            (Fraction(20), Fraction(20)), Fraction(13), model.exp_multiplier_bounds(card), interval)
        self.assertEqual(result["status"], "finite_supported")
        self.assertGreater(Fraction(result["temperature_residual_c"]), 0)
        self.assertFalse(result["exact_next_inner_membership"])
        self.assertLess(Fraction(result["next_temperature_interval_c"][0]), 20)
        self.assertGreater(Fraction(result["next_temperature_interval_c"][1]), 20)

    def test_two_step_boundary_projection_respects_full_current_enclosure(self):
        card, forcing = authored(2)
        p, rows = model._inputs(card, forcing)
        e = model.exp_multiplier_bounds(card)
        before = (Fraction(20) - Fraction(1, 10 ** 50), Fraction(20) + Fraction(1, 10 ** 50))
        first = model._command(p, rows[0], 0, Fraction(20), Fraction(10), Fraction(1),
            (Fraction("20.1"), Fraction("20.4")), Fraction(13), e, before)
        self.assertEqual(first["status"], "finite_supported")
        self.assertTrue(first["exact_next_inner_membership"])
        after = tuple(Fraction(v) for v in first["next_temperature_interval_c"])
        self.assertGreaterEqual(after[0], Fraction("20.1"))
        self.assertLessEqual(after[1], Fraction("20.4"))
        second = model._command(p, rows[1], 1, Fraction(first["temperature_after_c"]), Fraction(10), Fraction(1),
            (Fraction("19.5"), Fraction("20.5")), Fraction(13), e, after)
        self.assertEqual(second["status"], "finite_supported")
        self.assertEqual(second["temperature_before_interval_c"], first["next_temperature_interval_c"])
        self.assertTrue(second["continuous_comfort_supported"])

    def test_hostile_global_decimal_context_cannot_change_kernel(self):
        card, forcing = authored(2, wo="1", wg=".2")
        baseline = model.kernel(card, forcing, "13")
        with localcontext() as context:
            context.prec = 3
            context.rounding = ROUND_UP
            context.Emax = 2
            context.Emin = -2
            context.traps[Inexact] = True
            self.assertEqual(model.kernel(card, forcing, "13"), baseline)

    def test_invalid_domains_chronology_and_source_refuse(self):
        for token in ("NaN", "Infinity", 1.0):
            card, forcing = authored()
            forcing["rows"][0]["outdoor_c"] = token
            with self.assertRaises(ValueError):
                model.kernel(card, forcing, "13")
        card, forcing = authored(outdoor="-10", wo="1")
        with self.assertRaisesRegex(ValueError, "COP domain"):
            model.kernel(card, forcing, "13")
        card, forcing = authored()
        forcing["rows"][0]["index"] = 1
        with self.assertRaisesRegex(ValueError, "ordered"):
            model.kernel(card, forcing, "13")
        card, forcing = authored()
        card["flow_max_kg_s"] = "1"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            model.kernel(card, forcing, "13")
        with patch.object(model, "SOURCE_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "source drift"):
                model.kernel(*authored(), "13")


if __name__ == "__main__":
    unittest.main()
