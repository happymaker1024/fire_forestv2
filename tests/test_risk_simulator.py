import unittest

from app.data_loader import load_wildfire_data
from app.views.risk_simulator import _compute_simulated_risk


class RiskSimulatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df = load_wildfire_data()

    def test_default_scenario_includes_requested_counties_and_score_factors(self) -> None:
        simulated = _compute_simulated_risk(self.df, 3, 26, 14.2, "ALL")

        self.assertIn("경북 의성", simulated["시군구명"].tolist())
        self.assertIn("강원 강릉", simulated["시군구명"].tolist())
        self.assertTrue(
            {
                "과거이력점수",
                "건조도점수",
                "풍속점수",
                "기상점수",
            }.issubset(simulated.columns)
        )

    def test_weather_inputs_change_risk_but_keep_history_weight(self) -> None:
        default = _compute_simulated_risk(self.df, 3, 26, 14.2, "ALL").set_index(
            "시군구명"
        )
        mild_weather = _compute_simulated_risk(
            self.df, 3, 70, 1.0, "ALL"
        ).set_index("시군구명")

        for region in ("경북 의성", "강원 강릉"):
            self.assertGreater(
                default.loc[region, "기상점수"],
                mild_weather.loc[region, "기상점수"],
            )
            self.assertEqual(
                default.loc[region, "과거이력점수"],
                mild_weather.loc[region, "과거이력점수"],
            )
            self.assertGreater(
                default.loc[region, "위험지수"],
                mild_weather.loc[region, "위험지수"],
            )


if __name__ == "__main__":
    unittest.main()
