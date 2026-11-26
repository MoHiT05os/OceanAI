"""
Turnkey CLI for ForgeAI.
Supports:
1. Autonomous unattended factory run:
   python cli.py run --brief "I need an assistant that answers HR policy questions for shore staff" --docs "./data/hr_docs"
2. Interactive chat runner with any produced agent spec:
   python cli.py chat --spec "./artifacts/run_shore_hr_policy_assistant/agent.spec.yaml" --docs "./data/hr_docs"
"""
import argparse
import sys
import os

# Ensure package root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from forge.factory import ForgeAIFactory
from forge.runner import GenericChatRunner
from forge.schema import AgentSpec
from forge.tools.registry import ToolRegistry

def main():
    parser = argparse.ArgumentParser(description="ForgeAI: Autonomous Agent Factory & QA Optimizer")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Run command
    run_parser = subparsers.add_parser("run", help="Run the autonomous agent factory")
    run_parser.add_argument("--brief", type=str, required=True, help="1-paragraph user brief")
    run_parser.add_argument("--docs", type=str, required=True, help="Path to document folder")
    run_parser.add_argument("--domain", type=str, default="hr", choices=["hr", "maritime"], help="Domain hint for eval generation")
    run_parser.add_argument("--out", type=str, default="artifacts", help="Output directory for generated artifacts")
    run_parser.add_argument("--interactive", action="store_true", help="Enable interactive CLI intake interview")

    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Run interactive chat with a produced AgentSpec")
    chat_parser.add_argument("--spec", type=str, required=True, help="Path to agent.spec.yaml")
    chat_parser.add_argument("--docs", type=str, required=True, help="Path to document folder")

    args = parser.parse_args()

    if args.command == "run":
        print("\n" + "="*60)
        print("🚀 STARTING FORGEAI FACTORY PIPELINE")
        print("="*60)
        print(f"Brief: '{args.brief}'")
        print(f"Document Folder: '{args.docs}'")
        print("Mode: " + ("Interactive Intake" if args.interactive else "Autonomous Unattended Execution"))
        print("-"*60 + "\n")

        factory = ForgeAIFactory(output_dir=args.out)
        result = factory.run_factory(
            brief=args.brief,
            doc_folder=args.docs,
            interactive_intake=args.interactive,
            domain_hint=args.domain
        )

        print("\n" + "="*60)
        print("✅ FORGEAI PIPELINE COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"Artifacts Generated in: {result['run_dir']}")
        print(f"Agent Name: {result['agent_spec'].name}")
        print(f"Groundability Status: {result['requirements'].groundability_status}")
        print(f"Final Calibrated Score: {result['scorecards'][-1].pass_rate * 100:.1f}%")
        print(f"Report committed to: {os.path.join(result['run_dir'], 'HONEST_EVAL_REPORT.md')}\n")

    elif args.command == "chat":
        print(f"Loading Agent Specification: {args.spec}")
        with open(args.spec, "r", encoding="utf-8") as f:
            yaml_content = f.read()
        spec = AgentSpec.from_yaml(yaml_content)

        factory = ForgeAIFactory()
        doc_profiles = factory.load_documents(args.docs)
        indexed_docs = factory.index_for_runner(doc_profiles)
        runner = GenericChatRunner(spec, indexed_docs, ToolRegistry())

        print(f"\nAgent '{spec.name}' loaded. Type 'exit' to quit.\n" + "-"*50)
        while True:
            try:
                user_msg = input("\nYou: ").strip()
                if user_msg.lower() in ["exit", "quit", "q"]:
                    break
                if not user_msg:
                    continue
                out = runner.chat(user_msg)
                print(f"\n{spec.name}: {out['response']}")
            except (KeyboardInterrupt, EOFError):
                break
        print("\nSession ended.")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
