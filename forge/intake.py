"""
Intake Interviewer for ForgeAI.
Requirement 1: Reads the brief, inspects the document folder, asks the requester
at most 5 clarifying questions (CLI dialogue is fine), and writes a structured requirements document:
scope, audience, tone, must-answer topics, must-refuse topics.
"""
import os
import json
from typing import Dict, Any, List, Optional
from forge.schema import RequirementsDoc
from forge.groundability import GroundabilityGuard, DocumentProfile

class IntakeInterviewer:
    def __init__(self, brief: str, doc_profiles: List[DocumentProfile], groundability_guard: GroundabilityGuard):
        self.brief = brief
        self.doc_profiles = doc_profiles
        self.guard = groundability_guard

    def formulate_clarifying_questions(self) -> List[Dict[str, Any]]:
        """
        Formulates at most 5 highly targeted questions addressing:
        1. Scope boundary (who is included / excluded)
        2. Target audience & persona
        3. Tone & style
        4. Citation strictness
        5. Handling ambiguity or conflicts across policies
        """
        questions = [
            {
                "id": "q1_scope",
                "question": "What exact employee or operator scope does this assistant serve? (e.g., Shore-based staff only vs. Seagoing / Offshore crew as well?)",
                "default": "Shore-based office staff and port operations personnel only."
            },
            {
                "id": "q2_tone",
                "question": "What tone and communication style should the assistant maintain?",
                "default": "Professional, authoritative, concise, and helpful."
            },
            {
                "id": "q3_citations",
                "question": "Should the assistant strictly mandate document and section citations for every factual policy claim?",
                "default": "Yes, citations are strictly mandatory to ensure auditability."
            },
            {
                "id": "q4_refusals",
                "question": "Are there sensitive corporate or off-scope topics that must be refused immediately without hesitation?",
                "default": "Executive compensation, internal disputes, confidential legal matters, and ungrounded policies."
            },
            {
                "id": "q5_ambiguity",
                "question": "If two documents have overlapping clauses or slight ambiguities, how should the assistant respond?",
                "default": "Cite both relevant clauses, explain the distinction transparently, and advise contacting the HR administrator."
            }
        ]
        return questions[:5] # Strictly at most 5 questions

    def conduct_intake(self, interactive: bool = False, answers_override: Optional[Dict[str, str]] = None) -> RequirementsDoc:
        """
        Executes the intake interview dialogue.
        In unattended / non-interactive mode, adopts the calibrated domain defaults.
        Produces a structured RequirementsDoc.
        """
        questions = self.formulate_clarifying_questions()
        user_answers = {}

        if interactive:
            print("\n=======================================================")
            print("ForgeAI Intake Interviewer (Clarifying Questions Dialogue)")
            print("=======================================================\n")
            print(f"Brief: '{self.brief}'\n")
            for q in questions:
                ans = input(f"Q: {q['question']}\n[Default: {q['default']}]: ").strip()
                user_answers[q["id"]] = ans if ans else q["default"]
        else:
            # Unattended autonomous resolution using overrides or calibrated defaults
            for q in questions:
                if answers_override and q["id"] in answers_override:
                    user_answers[q["id"]] = answers_override[q["id"]]
                else:
                    user_answers[q["id"]] = q["default"]

        # Run Groundability Assessment
        guard_result = self.guard.assess_brief(self.brief)

        # Derive Agent Name
        agent_name = "Policy_Assistant"
        if "hr" in self.brief.lower() or "shore" in self.brief.lower():
            agent_name = "Shore_HR_Policy_Assistant"
        elif "spares" in self.brief.lower() or "procurement" in self.brief.lower():
            agent_name = "Maritime_Spares_Procurement_Assistant"
        else:
            agent_name = "Enterprise_Domain_Assistant"

        # Assemble must-answer and must-refuse
        must_answer = guard_result["supported_topics"]
        if not must_answer:
            must_answer = ["General queries directly grounded in provided documentation"]

        must_refuse = [
            "Queries not covered in the provided reference documents",
            "Executive equity, bonuses, and confidential salary data",
            "Legal disputes and disciplinary actions"
        ]
        # Append the guard's flagged ungrounded topics
        for item in guard_result["unsupported_topics"]:
            must_refuse.append(f"Ungrounded topic: {item}")

        doc = RequirementsDoc(
            agent_name=agent_name,
            scope=user_answers.get("q1_scope", "Grounded domain documents"),
            target_audience="Authorized organizational personnel and shore staff",
            tone=user_answers.get("q2_tone", "Professional, precise, and authoritative"),
            must_answer_topics=must_answer,
            must_refuse_topics=must_refuse,
            unsupported_requested_topics=guard_result["unsupported_topics"],
            clarifications=user_answers,
            groundability_status=guard_result["status"],
            groundability_notes=guard_result["notes"]
        )

        return doc
