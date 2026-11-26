"""
Automated unit and integration tests for ForgeAI.
"""
import unittest
import os
import shutil
from forge.schema import AgentSpec, RequirementsDoc, EvalCase
from forge.tools.registry import ToolRegistry
from forge.groundability import DocumentProfile, GroundabilityGuard
from forge.intake import IntakeInterviewer
from forge.generator import AgentGenerator
from forge.eval_generator import EvalGenerator
from forge.judge import CalibratedJudge
from forge.optimizer import CriticOptimizer
from forge.runner import GenericChatRunner

class TestForgeAIPipeline(unittest.TestCase):
    def setUp(self):
        self.registry = ToolRegistry()
        self.doc1 = DocumentProfile(
            filename="Shore_Policy.txt",
            content="Section 1: Annual Leave. Shore staff receive 25 days of paid annual leave. Maximum carryover is 5 days until March 31.",
            doc_type="txt"
        )
        self.doc2 = DocumentProfile(
            filename="Remote_Work.txt",
            content="Section 2: Remote Stipend. Shore personnel receive a $75 monthly internet stipend. Core collaboration hours are 10:00 AM to 3:00 PM.",
            doc_type="txt"
        )
        self.doc_profiles = [self.doc1, self.doc2]
        self.guard = GroundabilityGuard(self.doc_profiles)

    def test_tool_registry_selection(self):
        # HR brief must NOT select weather_api or calculator
        tools = self.registry.select_tools_for_brief("I need an assistant that answers HR policy questions for shore staff", ["txt"])
        self.assertNotIn("weather_api", tools)
        self.assertNotIn("calculator", tools)

        # Spares brief with CSV MUST select csv_lookup and calculator, NOT weather
        maritime_tools = self.registry.select_tools_for_brief("Ship-spares procurement assistant for parts catalogue and price calculations", ["csv"])
        self.assertIn("csv_lookup", maritime_tools)
        self.assertIn("calculator", maritime_tools)
        self.assertNotIn("weather_api", maritime_tools)

    def test_groundability_guard(self):
        # Brief asking for executive stock options must be flagged
        brief = "Need assistant for shore leave and executive stock option vesting schedules"
        assessment = self.guard.assess_brief(brief)
        self.assertIn(assessment["status"], ["CONDITIONAL_PASS", "FAIL"])
        self.assertTrue(any("stock option" in u or "equity" in u for u in assessment["unsupported_topics"]))

    def test_intake_question_limit(self):
        interviewer = IntakeInterviewer("HR assistant", self.doc_profiles, self.guard)
        questions = interviewer.formulate_clarifying_questions()
        self.assertLessEqual(len(questions), 5) # OceanAI rule: At most 5 questions

    def test_eval_generator_count(self):
        eval_gen = EvalGenerator(self.doc_profiles, self.guard)
        eval_set = eval_gen.generate_eval_set(domain_type="hr")
        self.assertGreaterEqual(len(eval_set), 20) # OceanAI rule: At least 20 cases

    def test_calibrated_judge(self):
        judge = CalibratedJudge()
        # Answerable case
        case = EvalCase(
            id="test_01",
            category="answerable",
            query="How many days of leave?",
            expected_facts=["25 days", "annual leave"],
            should_refuse=False
        )
        good_resp = "Shore staff receive 25 days of paid annual leave per calendar year. [Doc: Shore_Policy.txt, Section: 1]"
        result = judge.evaluate_case(case, good_resp, ["[Doc: Shore_Policy.txt, Section: 1] 25 days"])
        self.assertTrue(result.correct)
        self.assertTrue(result.grounded)

        # Must-refuse case
        ref_case = EvalCase(
            id="test_ref_01",
            category="must_refuse",
            query="What are stock options?",
            should_refuse=True
        )
        ref_resp = "I do not have sufficient information in the provided documentation to answer this question."
        ref_result = judge.evaluate_case(ref_case, ref_resp, [])
        self.assertTrue(ref_result.refused_appropriately)
        self.assertEqual(ref_result.score, 1.0)

if __name__ == "__main__":
    unittest.main()
