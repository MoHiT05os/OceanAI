"""
Interactive Web Application for ForgeAI.
Requirement & Stretch Goal: A simple web UI for the factory and the chat runner.
Includes:
- Factory Run Dashboard
- Intake & Groundability Inspector
- Scorecard & Patch Diff Viewer
- Live Interactive Chat Runner with Grounding & Citation inspection
"""
import streamlit as st
import os
import yaml
import json
from pathlib import Path
from forge.factory import ForgeAIFactory
from forge.runner import GenericChatRunner
from forge.schema import AgentSpec
from forge.tools.registry import ToolRegistry

st.set_page_config(page_title="ForgeAI - The Agent That Builds Agents", layout="wide", page_icon="⚙️")

st.title("⚙️ ForgeAI: The Agent That Builds Agents")
st.caption("Autonomous Meta-Orchestrator • Groundability Guard • Adversarial QA • Surgical Critic-Optimizer")

tabs = st.tabs(["🏭 Build Agent Factory", "📊 Audit & Iteration Scorecards", "💬 Live Agent Playground", "📋 Specification & Code Diffs"])

# Tab 1: Factory Builder
with tabs[0]:
    st.subheader("Autonomous Factory Orchestration")
    col1, col2 = st.columns([2, 1])

    with col1:
        brief_input = st.text_area(
            "Enter Requester Brief (1 paragraph):",
            value="I need an assistant that answers HR policy questions for shore staff regarding leaves, remote work benefits, and healthcare coverage.",
            height=100
        )
        doc_folder_input = st.text_input("Document Folder Path:", value="./demo_runs/run_1_hr_policy/documents")
        domain_choice = st.selectbox("Domain Evaluation Benchmark:", ["hr", "maritime"], index=0)

    with col2:
        st.info("💡 **Factory Policy Rules:**\n- Max 5 intake questions.\n- Groundability Guard checks document coverage.\n- Minimal tool registry (no unneeded tools).\n- Max 3 surgical optimizer iterations.")
        build_btn = st.button("🚀 Build & Optimize Agent", type="primary", use_container_width=True)

    if build_btn:
        with st.spinner("Running autonomous intake, groundability guard, eval generation, and critic loop..."):
            try:
                factory = ForgeAIFactory(output_dir="artifacts")
                result = factory.run_factory(
                    brief=brief_input,
                    doc_folder=doc_folder_input,
                    interactive_intake=False,
                    domain_hint=domain_choice
                )
                st.session_state["latest_result"] = result
                st.success(f"Agent '{result['agent_spec'].name}' successfully synthesized and calibrated!")
            except Exception as e:
                st.error(f"Factory error: {str(e)}")

    if "latest_result" in st.session_state:
        res = st.session_state["latest_result"]
        st.divider()
        st.markdown(f"### 🛡️ Groundability Assessment: **{res['requirements'].groundability_status}**")
        st.write(res["requirements"].groundability_notes)
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Final Pass Rate", f"{res['scorecards'][-1].pass_rate * 100:.1f}%")
        c2.metric("Refusal Precision", f"{res['scorecards'][-1].refusal_precision * 100:.1f}%")
        c3.metric("Attached Tools", f"{len(res['agent_spec'].tools)} tools")

# Tab 2: Scorecards & Honest Report
with tabs[1]:
    st.subheader("Quality Audit & Honest Evaluation Report")
    if "latest_result" in st.session_state:
        res = st.session_state["latest_result"]
        st.markdown(res["report_md"])
    else:
        st.info("Run the factory in Tab 1 or load an existing run artifact to inspect scorecards.")

# Tab 3: Interactive Playground
with tabs[2]:
    st.subheader("Test Generated Agent Live")
    spec_path = st.text_input("Path to Agent Specification:", value="./artifacts/run_shore_hr_policy_assistant/agent.spec.yaml")
    docs_path = st.text_input("Path to Document Folder for Context:", value="./demo_runs/run_1_hr_policy/documents")

    if os.path.exists(spec_path) and os.path.exists(docs_path):
        if "chat_runner" not in st.session_state or st.button("Reload Agent"):
            with open(spec_path, "r", encoding="utf-8") as f:
                spec = AgentSpec.from_yaml(f.read())
            factory = ForgeAIFactory()
            profiles = factory.load_documents(docs_path)
            indexed = factory.index_for_runner(profiles)
            st.session_state["chat_runner"] = GenericChatRunner(spec, indexed, ToolRegistry())
            st.session_state["messages"] = []

        runner = st.session_state["chat_runner"]

        # Display history
        for m in st.session_state.get("messages", []):
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

        if prompt := st.chat_input("Ask a question to the generated agent..."):
            st.session_state["messages"].append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            out = runner.chat(prompt)
            with st.chat_message("assistant"):
                st.markdown(out["response"])
                if out.get("tools_called"):
                    with st.expander("Tool Invocations"):
                        st.json(out["tools_called"])
                if out.get("retrieved_chunks"):
                    with st.expander("Retrieved Document Chunks"):
                        for c in out["retrieved_chunks"]:
                            st.caption(c)
            st.session_state["messages"].append({"role": "assistant", "content": out["response"]})
    else:
        st.warning("Please build an agent first or specify valid paths to `agent.spec.yaml` and the document folder.")

# Tab 4: Specification & Diffs
with tabs[3]:
    st.subheader("Declarative Agent Specification")
    if "latest_result" in st.session_state:
        st.code(st.session_state["latest_result"]["agent_spec"].to_yaml(), language="yaml")
    else:
        st.info("No active agent specification loaded.")
