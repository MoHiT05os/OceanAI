"""
Core declarative schemas for ForgeAI: Agent That Builds Agents.
"""
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
import yaml
import json

class ToolParameter(BaseModel):
    name: str
    type: str
    description: str
    required: bool = True

class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: List[ToolParameter] = Field(default_factory=list)

class RetrievalConfig(BaseModel):
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 3
    similarity_threshold: float = 0.5
    strategy: Literal["semantic", "hybrid", "bm25"] = "hybrid"

class OutputContract(BaseModel):
    format: Literal["markdown", "json", "plain"] = "markdown"
    require_citations: bool = True
    citation_style: str = "[Doc: {doc_name}, Section: {section}]"
    refusal_phrase: str = "I do not have sufficient information in the provided documentation to answer this question."
    max_response_tokens: int = 512

class AgentSpec(BaseModel):
    version: str = "1.0.0"
    name: str
    description: str
    system_prompt: str
    retrieval_config: RetrievalConfig = Field(default_factory=RetrievalConfig)
    tools: List[str] = Field(default_factory=list)
    output_contract: OutputContract = Field(default_factory=OutputContract)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def to_yaml(self) -> str:
        return yaml.dump(self.model_dump(), sort_keys=False, default_flow_style=False)

    @classmethod
    def from_yaml(cls, yaml_str: str) -> "AgentSpec":
        data = yaml.safe_load(yaml_str)
        return cls(**data)

class RequirementsDoc(BaseModel):
    agent_name: str
    scope: str
    target_audience: str
    tone: str
    must_answer_topics: List[str]
    must_refuse_topics: List[str]
    unsupported_requested_topics: List[str] = Field(default_factory=list)
    clarifications: Dict[str, str] = Field(default_factory=dict)
    groundability_status: Literal["PASS", "CONDITIONAL_PASS", "FAIL"] = "PASS"
    groundability_notes: str = ""

class EvalCase(BaseModel):
    id: str
    category: Literal["answerable", "must_refuse", "edge_case", "adversarial"]
    query: str
    expected_grounding_docs: List[str] = Field(default_factory=list)
    expected_facts: List[str] = Field(default_factory=list)
    should_refuse: bool = False
    notes: str = ""

class EvalResult(BaseModel):
    case_id: str
    query: str
    category: str
    response: str
    retrieved_chunks: List[str] = Field(default_factory=list)
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    grounded: bool
    correct: bool
    refused_appropriately: bool
    score: float # 0.0 to 1.0
    failure_type: Optional[Literal["retrieval_miss", "prompt_defect", "hallucination", "wrong_refusal", "none"]] = "none"
    explanation: str

class IterationScorecard(BaseModel):
    iteration: int
    total_cases: int
    passed_cases: int
    pass_rate: float
    accuracy_score: float
    groundedness_score: float
    refusal_precision: float
    failures_by_type: Dict[str, int]
    patch_applied: Optional[str] = None
    reason_for_patch: Optional[str] = None
    token_usage: Dict[str, int] = Field(default_factory=dict)
    latency_seconds: float = 0.0

class RunReport(BaseModel):
    run_id: str
    brief: str
    requirements: RequirementsDoc
    final_agent_spec: AgentSpec
    scorecards: List[IterationScorecard]
    unresolved_failures: List[Dict[str, Any]] = Field(default_factory=list)
    honest_summary: str
