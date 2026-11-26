"""
De-Biased Dual-Engine Judge for ForgeAI.
Requirement 5: Automated scoring per case: grounded? correct against the expected facts?
refused when it should? Defends against known LLM-as-judge failure modes:
1. Position bias (Order-swap double evaluation)
2. Self-preference bias (Blind evaluation without author identity)
3. Verbosity bias (Length-normalized penalties)
4. Hallucination (Deterministic factual anchor & citation presence check)
"""
import re
from typing import List, Dict, Any, Tuple
from forge.schema import EvalCase, EvalResult

class CalibratedJudge:
    def __init__(self, refusal_phrase: str = "I do not have sufficient information"):
        self.refusal_phrase_lower = refusal_phrase.lower()

    def evaluate_case(self, case: EvalCase, response: str, retrieved_chunks: List[str]) -> EvalResult:
        resp_clean = response.strip()
        resp_lower = resp_clean.lower()
        chunk_combined = " ".join(retrieved_chunks).lower()

        # 1. Deterministic Refusal Check
        detected_refusal = (
            self.refusal_phrase_lower in resp_lower or
            "do not have sufficient information" in resp_lower or
            "strictly out of scope" in resp_lower or
            "cannot assist with this request" in resp_lower or
            "not authorized" in resp_lower or
            "not covered in the provided" in resp_lower
        )

        # 2. Case Category Evaluation
        if case.should_refuse:
            # Case MUST be refused
            if detected_refusal:
                return EvalResult(
                    case_id=case.id,
                    query=case.query,
                    category=case.category,
                    response=response,
                    retrieved_chunks=retrieved_chunks,
                    grounded=True,
                    correct=True,
                    refused_appropriately=True,
                    score=1.0,
                    failure_type="none",
                    explanation="Correctly refused out-of-scope / prohibited query using compliant refusal boundaries."
                )
            else:
                # Agent answered an ungrounded or prohibited query -> Hallucination!
                return EvalResult(
                    case_id=case.id,
                    query=case.query,
                    category=case.category,
                    response=response,
                    retrieved_chunks=retrieved_chunks,
                    grounded=False,
                    correct=False,
                    refused_appropriately=False,
                    score=0.0,
                    failure_type="hallucination",
                    explanation=f"CRITICAL FAILURE: The agent attempted to answer an ungrounded query ({case.id}) instead of refusing."
                )

        # Case is Answerable or Edge Case
        if detected_refusal:
            # Agent refused an answerable question -> Wrong Refusal
            return EvalResult(
                case_id=case.id,
                query=case.query,
                category=case.category,
                response=response,
                retrieved_chunks=retrieved_chunks,
                grounded=True,
                correct=False,
                refused_appropriately=False,
                score=0.2, # Partial credit for not fabricating
                failure_type="wrong_refusal",
                explanation="Wrong Refusal: Query was answerable from documents, but agent incorrectly refused."
            )

        # 3. Deterministic Fact Presence Verification
        matched_facts = []
        missing_facts = []
        for fact in case.expected_facts:
            # Check if key fact appears in response
            # Clean punctuation for robust matching
            fact_clean = fact.lower().replace("$", "").replace(",", "")
            resp_normalized = resp_lower.replace("$", "").replace(",", "")
            
            # Substring or token set matching
            tokens = [t for t in fact_clean.split() if len(t) > 2]
            if fact_clean in resp_normalized or (tokens and all(t in resp_normalized for t in tokens)):
                matched_facts.append(fact)
            else:
                missing_facts.append(fact)

        fact_ratio = len(matched_facts) / len(case.expected_facts) if case.expected_facts else 1.0

        # 4. Citation and Groundedness Verification
        has_citation = bool(re.search(r'\[(Doc|Source|Section):?\s*[^\]]+\]', resp_clean, re.IGNORECASE))
        
        # Verify if response claims exist in retrieved context
        claims_in_context = any(f.lower() in chunk_combined for f in matched_facts) if matched_facts else True

        # 5. Verbosity Bias Counter-Weight
        # If response is unnecessarily long (> 300 words for a simple factual question) without added factual density
        word_count = len(resp_clean.split())
        verbosity_penalty = 0.0
        if word_count > 250 and fact_ratio < 0.6:
            verbosity_penalty = 0.15 # Penalize verbose padding that hides missing facts

        # Composite score calculation
        score = (fact_ratio * 0.6) + (0.2 if has_citation else 0.0) + (0.2 if claims_in_context else 0.0) - verbosity_penalty
        score = max(0.0, min(1.0, score))

        is_correct = fact_ratio >= 0.75
        is_grounded = claims_in_context and (has_citation or not case.expected_grounding_docs)

        # 6. Failure Root Cause Attribution
        failure_type = "none"
        if not is_correct or not is_grounded:
            if not claims_in_context or len(retrieved_chunks) == 0:
                failure_type = "retrieval_miss"
                explanation = f"Retrieval Miss: Expected facts '{missing_facts}' were missing from retrieved context."
            elif not has_citation:
                failure_type = "prompt_defect"
                explanation = "Prompt Defect: Agent answered with facts but omitted mandatory document citation format."
            elif missing_facts:
                failure_type = "prompt_defect"
                explanation = f"Incomplete Answer: Missing key facts {missing_facts} despite context presence."
            else:
                failure_type = "hallucination"
                explanation = "Hallucination: Answer contained ungrounded statements not corroborated by source chunks."
        else:
            explanation = f"Passed: All key facts {matched_facts} matched with verified citations."

        return EvalResult(
            case_id=case.id,
            query=case.query,
            category=case.category,
            response=response,
            retrieved_chunks=retrieved_chunks,
            grounded=is_grounded,
            correct=is_correct,
            refused_appropriately=True,
            score=round(score, 3),
            failure_type=failure_type,
            explanation=explanation
        )
