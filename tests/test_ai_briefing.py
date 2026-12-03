import json
import os
import sys
import unittest
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from app.ai_briefing import generate_ai_briefing, render_template_briefing
from app.analytics import build_briefing_context, filter_wildfire_data
from app.data_loader import load_wildfire_data


class AIBriefingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df = load_wildfire_data()
        common_filters = {
            "years": None,
            "sido": "강원",
            "causes": None,
            "area_filter": "전체",
            "keyword": "",
        }
        cls.scope = filter_wildfire_data(
            cls.df,
            sigungus=["고성"],
            months=[2, 3, 4],
            **common_filters,
        )
        peers = filter_wildfire_data(
            cls.df,
            months=[2, 3, 4],
            **common_filters,
        )
        cls.peers = peers[~peers["발생장소_시군구"].isin(["고성"])]
        cls.context = build_briefing_context(
            cls.scope,
            "강원 (고성)",
            "봄철 산불조심기간 (2~4월)",
            cls.peers,
        )

    def test_context_is_scoped_and_contains_same_province_comparisons(self) -> None:
        self.assertEqual(self.context["총발생건수"], 7)
        self.assertEqual(round(self.context["총피해면적_ha"], 2), 1.43)
        self.assertEqual(len(self.context["동일시도_비교시군"]), 3)
        self.assertTrue(
            all(peer["시군구"] != "고성" for peer in self.context["동일시도_비교시군"])
        )
        self.assertNotIn("비교기준_전체건수", self.context)
        self.assertIn("동일 시도 비교 시군", render_template_briefing(self.context))

    def test_missing_key_uses_measured_template(self) -> None:
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": ""}),
            patch("app.ai_briefing.load_dotenv"),
        ):
            markdown, mode, notice = generate_ai_briefing(self.context)

        self.assertEqual(mode, "fallback")
        self.assertIn("OPENAI_API_KEY", notice)
        self.assertIn("7건", markdown)
        self.assertIn("1.43 ha", markdown)

    def test_openai_success_receives_only_aggregate_context_with_20s_timeout(self) -> None:
        captured: dict[str, Any] = {}

        class FakeOpenAI:
            def __init__(self, *, api_key: str, timeout: float) -> None:
                captured["api_key"] = api_key
                captured["timeout"] = timeout
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(create=self.create)
                )

            def create(self, **kwargs: object) -> SimpleNamespace:
                captured["request"] = kwargs
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(content="mocked briefing")
                        )
                    ]
                )

        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-dummy-key"}),
            patch("app.ai_briefing.load_dotenv"),
            patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=FakeOpenAI)}),
        ):
            markdown, mode, _ = generate_ai_briefing(self.context)

        request = captured["request"]
        user_prompt = request["messages"][1]["content"]
        self.assertEqual(mode, "llm")
        self.assertEqual(markdown, "mocked briefing")
        self.assertEqual(captured["timeout"], 20.0)
        self.assertIn(
            json.dumps(self.context, ensure_ascii=False, indent=2),
            user_prompt,
        )
        self.assertNotIn("발생장소_시군구", user_prompt)

    def test_api_failure_uses_template_without_exception_details(self) -> None:
        class FailingOpenAI:
            def __init__(self, **_: object) -> None:
                raise TimeoutError("simulated timeout details")

        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-dummy-key"}),
            patch("app.ai_briefing.load_dotenv"),
            patch.dict(sys.modules, {"openai": SimpleNamespace(OpenAI=FailingOpenAI)}),
        ):
            markdown, mode, notice = generate_ai_briefing(self.context)

        self.assertEqual(mode, "fallback")
        self.assertIn("TimeoutError", notice)
        self.assertNotIn("simulated timeout details", notice)
        self.assertNotIn("Traceback", notice)
        self.assertIn("7건", markdown)


if __name__ == "__main__":
    unittest.main()
