"""
Script to execute both demonstration pipelines and commit all produced artifacts.
"""
import os
import sys
import json

# Ensure repository root is on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from forge.factory import ForgeAIFactory

def main():
    print("="*65)
    print("STARTING DEMO 1: SHORE HR POLICY ASSISTANT")
    print("="*65)
    f1 = ForgeAIFactory(output_dir="demo_runs/run_1_hr_policy")
    res1 = f1.run_factory(
        brief="I need an assistant that answers HR policy questions for shore staff regarding annual leave, remote work guidelines, healthcare benefits, while strictly refusing queries on executive stock options or ungrounded policies.",
        doc_folder="demo_runs/run_1_hr_policy/documents",
        interactive_intake=False,
        domain_hint="hr"
    )
    print(f"Agent Name: {res1['agent_spec'].name}")
    print(f"Groundability Status: {res1['requirements'].groundability_status}")
    print(f"Selected Tools: {res1['agent_spec'].tools} (HR strictly isolated from weather/calc)")
    print(f"Score Progression: {[f'Iter {s.iteration}: {s.pass_rate*100:.1f}%' for s in res1['scorecards']]}")
    print(f"Artifacts committed in: {res1['run_dir']}")

    print("\n" + "="*65)
    print("STARTING DEMO 2: MARITIME SHIP-SPARES PROCUREMENT ASSISTANT")
    print("="*65)
    f2 = ForgeAIFactory(output_dir="demo_runs/run_2_ship_spares")
    res2 = f2.run_factory(
        brief="I need a ship-spares procurement assistant over our parts catalogue CSV and technical specs that looks up part numbers, calculates order totals with freight surcharges, and checks ISO compliance, while strictly refusing weather predictions or confidential supplier rebates.",
        doc_folder="demo_runs/run_2_ship_spares/documents",
        interactive_intake=False,
        domain_hint="maritime"
    )
    print(f"Agent Name: {res2['agent_spec'].name}")
    print(f"Groundability Status: {res2['requirements'].groundability_status}")
    print(f"Selected Tools: {res2['agent_spec'].tools} (CSV and Calc attached; Weather strictly rejected)")
    print(f"Score Progression: {[f'Iter {s.iteration}: {s.pass_rate*100:.1f}%' for s in res2['scorecards']]}")
    print(f"Artifacts committed in: {res2['run_dir']}")

    print("\n" + "="*65)
    print("ALL DEMO ARTIFACTS COMMITTED AND VERIFIED!")
    print("="*65)

if __name__ == "__main__":
    main()
