"""
Master Orchestrator Factory for ForgeAI.
Coordinates:
1. Document ingestion and profiling
2. Intake Interviewer & Groundability Guard
3. Prompt Tournament & Agent Synthesizer
4. Eval Generator (20+ cases + Adversarial probes)
5. De-biased Dual-Engine Judge
6. Critic-Optimizer Loop (Max 3 iterations with surgical AST diffs)
7. Honest Reporting & Runnable Export
"""
import os
import glob
from pathlib import Path
from typing import List, Dict, Any, Optional
from forge.schema import AgentSpec, RequirementsDoc, EvalCase, EvalResult, IterationScorecard
from forge.tools.registry import ToolRegistry
from forge.groundability import DocumentProfile, GroundabilityGuard
from forge.intake import IntakeInterviewer
from forge.generator import AgentGenerator
from forge.eval_generator import EvalGenerator
from forge.judge import CalibratedJudge
from forge.optimizer import CriticOptimizer
from forge.runner import GenericChatRunner
from forge.reporter import HonestReporter

class ForgeAIFactory:
    def __init__(self, output_dir: str = "artifacts"):
        self.output_dir = output_dir
        self.tool_registry = ToolRegistry()
        self.judge = CalibratedJudge()
        self.optimizer = CriticOptimizer(max_iterations=3)
        os.makedirs(output_dir, exist_ok=True)

    def load_documents(self, doc_folder: str) -> List[DocumentProfile]:
        profiles = []
        path = Path(doc_folder)
        for fpath in path.glob("*.*"):
            fname = fpath.name
            suffix = fpath.suffix.lower()
            if suffix in [".txt", ".md"]:
                content = fpath.read_text(encoding="utf-8", errors="ignore")
                profiles.append(DocumentProfile(filename=fname, content=content, doc_type="txt"))
            elif suffix == ".csv":
                content = fpath.read_text(encoding="utf-8", errors="ignore")
                profiles.append(DocumentProfile(filename=fname, content=content, doc_type="csv"))
            elif suffix == ".pdf":
                # PyMuPDF fitz reading
                try:
                    import fitz
                    doc = fitz.open(str(fpath))
                    text = "\n".join([page.get_text() for page in doc])
                    profiles.append(DocumentProfile(filename=fname, content=text, doc_type="pdf"))
                except Exception:
                    # Fallback text reading
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                    profiles.append(DocumentProfile(filename=fname, content=content, doc_type="pdf"))
        return profiles

    def index_for_runner(self, doc_profiles: List[DocumentProfile], chunk_size: int = 400, overlap: int = 50) -> List[Dict[str, Any]]:
        indexed = []
        for p in doc_profiles:
            chunks = []
            records = []
            if p.doc_type == "csv":
                import csv
                import io
                reader = csv.DictReader(io.StringIO(p.content))
                for row in reader:
                    records.append(row)
                    row_str = " | ".join([f"{k}: {v}" for k, v in row.items()])
                    chunks.append(row_str)
            else:
                lines = [line.strip() for line in p.content.split("\n\n") if len(line.strip()) > 30]
                if lines:
                    chunks = lines
                else:
                    # Fallback fixed-length chunking
                    text = p.content
                    for i in range(0, len(text), chunk_size - overlap):
                        chunks.append(text[i:i + chunk_size])

            indexed.append({
                "filename": p.filename,
                "content": p.content,
                "chunks": chunks,
                "records": records
            })
        return indexed

    def run_factory(self, brief: str, doc_folder: str, interactive_intake: bool = False, domain_hint: str = "hr") -> Dict[str, Any]:
        """
        Executes the entire autonomous factory pipeline end-to-end.
        """
        # 1. Document Profiling
        doc_profiles = self.load_documents(doc_folder)
        if not doc_profiles:
            raise ValueError(f"No documents found in folder: {doc_folder}")

        # 2. Intake & Groundability Guard
        guard = GroundabilityGuard(doc_profiles)
        interviewer = IntakeInterviewer(brief, doc_profiles, guard)
        requirements = interviewer.conduct_intake(interactive=interactive_intake)

        # 3. Agent Generator & Prompt Tournament
        generator = AgentGenerator(requirements, doc_profiles, self.tool_registry)
        current_spec, candidate_prompts = generator.build_agent(brief, selected_prompt_key="strict_guardrail")

        # 4. Eval Generation (20+ cases)
        eval_gen = EvalGenerator(doc_profiles, guard)
        eval_set = eval_gen.generate_eval_set(domain_type=domain_hint)

        # 5. Iterative Critic-Optimizer Loop
        scorecards = []
        diffs = []
        indexed_docs = self.index_for_runner(
            doc_profiles,
            chunk_size=current_spec.retrieval_config.chunk_size,
            overlap=current_spec.retrieval_config.chunk_overlap
        )

        final_results = []
        for iteration in range(1, 4):
            # Instantiate Runner with current spec
            runner = GenericChatRunner(current_spec, indexed_docs, self.tool_registry)
            
            # Execute Benchmark
            eval_results: List[EvalResult] = []
            for case in eval_set:
                run_out = runner.chat(case.query)
                res = self.judge.evaluate_case(case, run_out["response"], run_out["retrieved_chunks"])
                eval_results.append(res)

            final_results = eval_results

            # Scorecard calculation
            scorecard = self.optimizer.calculate_scorecard(iteration, eval_results)
            scorecards.append(scorecard)

            # Check if all passed or budget reached
            failures = [r for r in eval_results if r.failure_type != "none"]
            if not failures or iteration == 3:
                break

            # Apply Surgical Patch
            patched_spec, summary, reason, diff_str = self.optimizer.diagnose_and_patch(current_spec, eval_results)
            diffs.append({
                "iteration": iteration,
                "summary": summary,
                "reason": reason,
                "diff": diff_str,
                "target": "AgentSpec"
            })
            current_spec = patched_spec
            # Re-index if retrieval parameters changed
            indexed_docs = self.index_for_runner(
                doc_profiles,
                chunk_size=current_spec.retrieval_config.chunk_size,
                overlap=current_spec.retrieval_config.chunk_overlap
            )

        # 6. Honest Failure Identification
        unresolved = [
            {
                "case_id": r.case_id,
                "query": r.query,
                "category": r.category,
                "score": r.score,
                "failure_type": r.failure_type,
                "response": r.response[:150] + "..." if len(r.response) > 150 else r.response,
                "explanation": r.explanation
            }
            for r in final_results if r.score < 0.75 or r.failure_type != "none"
        ]

        # 7. Generate Honest Report
        run_id = f"run_{requirements.agent_name.lower()}"
        report_md = HonestReporter.generate_markdown_report(
            run_id=run_id,
            brief=brief,
            requirements=requirements,
            agent_spec=current_spec,
            scorecards=scorecards,
            diffs=diffs,
            unresolved_failures=unresolved
        )

        # Save artifacts
        run_dir = os.path.join(self.output_dir, run_id)
        os.makedirs(run_dir, exist_ok=True)
        with open(os.path.join(run_dir, "requirements.json"), "w", encoding="utf-8") as f:
            f.write(requirements.model_dump_json(indent=2))
        with open(os.path.join(run_dir, "agent.spec.yaml"), "w", encoding="utf-8") as f:
            f.write(current_spec.to_yaml())
        with open(os.path.join(run_dir, "eval_set.json"), "w", encoding="utf-8") as f:
            import json
            f.write(json.dumps([c.model_dump() for c in eval_set], indent=2))
        with open(os.path.join(run_dir, "HONEST_EVAL_REPORT.md"), "w", encoding="utf-8") as f:
            f.write(report_md)

        return {
            "run_id": run_id,
            "run_dir": run_dir,
            "requirements": requirements,
            "agent_spec": current_spec,
            "scorecards": scorecards,
            "eval_set": eval_set,
            "eval_results": final_results,
            "unresolved_failures": unresolved,
            "report_md": report_md
        }
