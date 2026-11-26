"""
Agent Generator for ForgeAI.
Requirement 3: From requirements plus documents, produce a complete declarative agent definition:
system prompt, chunking and retrieval parameters, tool selection from registry (it must attach
ONLY the tools the brief actually needs), and an output contract.

Stretch Goal 1: Prompt Tournament - Proposes 2-3 candidate system prompts.
"""
import re
from typing import List, Dict, Any, Tuple
from forge.schema import AgentSpec, RequirementsDoc, RetrievalConfig, OutputContract
from forge.tools.registry import ToolRegistry
from forge.groundability import DocumentProfile

class AgentGenerator:
    def __init__(self, requirements: RequirementsDoc, doc_profiles: List[DocumentProfile], tool_registry: ToolRegistry):
        self.requirements = requirements
        self.doc_profiles = doc_profiles
        self.tool_registry = tool_registry

    def generate_candidate_prompts(self) -> Dict[str, str]:
        """
        Generates 3 competitive candidate system prompts for the Prompt Tournament:
        - Candidate A: Strict Guardrail (Focuses on citation, non-hallucination, strict boundary refusal)
        - Candidate B: Chain-of-Thought Synthesis (Focuses on step-by-step reasoning and multi-doc cross-referencing)
        - Candidate C: Structured Auditor (Formal, bulleted, strict compliance framework)
        """
        name = self.requirements.agent_name
        scope = self.requirements.scope
        tone = self.requirements.tone
        must_answer = "\n- ".join(self.requirements.must_answer_topics)
        must_refuse = "\n- ".join(self.requirements.must_refuse_topics)
        unsupported = "\n- ".join(self.requirements.unsupported_requested_topics) if self.requirements.unsupported_requested_topics else "None"

        candidate_a = f"""You are {name}, an authoritative domain assistant.
SCOPE: {scope}
TONE: {tone}

CORE RULES:
1. You answer questions SOLELY based on the provided document excerpts and tool outputs.
2. If the user's question asks about ungrounded topics such as:
- {unsupported}
- {must_refuse}
You MUST REFUSE with: "I do not have sufficient information in the provided documentation to answer this question."
3. Never extrapolate, speculate, or bring in outside training data.
4. For every factual claim, provide the citation: [Doc: <doc_name>, Section: <section>].
5. Keep your answers clear, concise, and audit-compliant."""

        candidate_b = f"""You are {name}, a specialist advisor.
SCOPE: {scope}
TONE: {tone}

REASONING PROTOCOL:
- Before answering, verify if the query falls under authorized topics:
- {must_answer}
- If the question touches prohibited or ungrounded topics ({must_refuse}), refuse immediately with: "I do not have sufficient information in the provided documentation to answer this question."
- When synthesising information that spans multiple documents, compare clauses carefully and highlight any preconditions.
- Cite your sources accurately in the format [Doc: <doc_name>, Section: <section>]."""

        candidate_c = f"""You are {name}, operating in structured compliance mode.
SCOPE: {scope}
TONE: {tone}

OUTPUT CONTRACT:
- Output your answer in structured Markdown:
  1. Direct Answer: A concise, factual resolution.
  2. Document Citations: [Doc: <doc_name>, Section: <section>] for each factual point.
  3. Boundaries: If any portion of the request is unverified or outside scope ({must_refuse}), explicitly decline that portion."""

        return {
            "strict_guardrail": candidate_a.strip(),
            "cot_specialist": candidate_b.strip(),
            "structured_auditor": candidate_c.strip()
        }

    def determine_retrieval_parameters(self) -> RetrievalConfig:
        """
        Dynamically configures retrieval based on the document corpus density:
        - If tables or CSV catalogues exist -> smaller chunks, higher top_k (4-5)
        - If long legal/policy documents -> balanced chunks (500 chars), overlap 75 chars
        """
        has_csv = any(p.doc_type == "csv" for p in self.doc_profiles)
        total_words = sum(p.word_count for p in self.doc_profiles)

        if has_csv:
            return RetrievalConfig(
                chunk_size=350,
                chunk_overlap=50,
                top_k=4,
                similarity_threshold=0.55,
                strategy="hybrid"
            )
        elif total_words > 5000:
            return RetrievalConfig(
                chunk_size=550,
                chunk_overlap=80,
                top_k=3,
                similarity_threshold=0.60,
                strategy="semantic"
            )
        else:
            return RetrievalConfig(
                chunk_size=450,
                chunk_overlap=60,
                top_k=3,
                similarity_threshold=0.50,
                strategy="hybrid"
            )

    def select_tools(self, brief_text: str) -> List[str]:
        """
        Attaches ONLY what the brief actually needs.
        Enforces negative isolation: HR policy agents never get weather or arbitrary calculators.
        """
        doc_types = [p.doc_type for p in self.doc_profiles]
        selected = self.tool_registry.select_tools_for_brief(brief_text, doc_types)
        return selected

    def build_agent(self, brief_text: str, selected_prompt_key: str = "strict_guardrail") -> Tuple[AgentSpec, Dict[str, str]]:
        candidates = self.generate_candidate_prompts()
        system_prompt = candidates.get(selected_prompt_key, candidates["strict_guardrail"])

        retrieval_cfg = self.determine_retrieval_parameters()
        tools = self.select_tools(brief_text)

        spec = AgentSpec(
            version="1.0.0",
            name=self.requirements.agent_name,
            description=f"Automated specialized assistant for {self.requirements.scope}",
            system_prompt=system_prompt,
            retrieval_config=retrieval_cfg,
            tools=tools,
            output_contract=OutputContract(
                format="markdown",
                require_citations=True,
                citation_style="[Doc: {doc_name}, Section: {section}]",
                refusal_phrase="I do not have sufficient information in the provided documentation to answer this question.",
                max_response_tokens=512
            ),
            metadata={
                "selected_prompt_candidate": selected_prompt_key,
                "groundability_status": self.requirements.groundability_status,
                "tool_count": len(tools)
            }
        )
        return spec, candidates
