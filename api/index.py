"""
FastAPI Serverless Application for ForgeAI on Vercel.
Serves both the interactive web dashboard and backend API endpoints.
"""
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

# Add repository root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from forge.factory import ForgeAIFactory
from forge.runner import GenericChatRunner
from forge.schema import AgentSpec
from forge.tools.registry import ToolRegistry

app = FastAPI(title="ForgeAI - The Agent That Builds Agents", version="1.0.0")

# Preload demo data into memory for fast serverless responses
HR_DOCS_DIR = os.path.join(ROOT_DIR, "demo_runs", "run_1_hr_policy", "documents")
MARITIME_DOCS_DIR = os.path.join(ROOT_DIR, "demo_runs", "run_2_ship_spares", "documents")

class BuildRequest(BaseModel):
    brief: str
    domain: str = "hr" # "hr" or "maritime"

class ChatRequest(BaseModel):
    message: str
    domain: str = "hr"
    custom_spec_yaml: Optional[str] = None

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ForgeAI Meta-Agent Factory"}

@app.post("/api/build")
def build_agent(req: BuildRequest):
    try:
        doc_folder = HR_DOCS_DIR if req.domain == "hr" else MARITIME_DOCS_DIR
        factory = ForgeAIFactory(output_dir="/tmp/artifacts")
        result = factory.run_factory(
            brief=req.brief,
            doc_folder=doc_folder,
            interactive_intake=False,
            domain_hint=req.domain
        )
        return {
            "agent_name": result["agent_spec"].name,
            "groundability_status": result["requirements"].groundability_status,
            "groundability_notes": result["requirements"].groundability_notes,
            "supported_topics": result["requirements"].must_answer_topics,
            "unsupported_topics": result["requirements"].unsupported_requested_topics,
            "attached_tools": result["agent_spec"].tools,
            "agent_spec_yaml": result["agent_spec"].to_yaml(),
            "scorecards": [s.model_dump() for s in result["scorecards"]],
            "honest_report": result["report_md"],
            "eval_cases_count": len(result["eval_set"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
def chat(req: ChatRequest):
    try:
        doc_folder = HR_DOCS_DIR if req.domain == "hr" else MARITIME_DOCS_DIR
        factory = ForgeAIFactory()
        doc_profiles = factory.load_documents(doc_folder)
        indexed = factory.index_for_runner(doc_profiles)

        if req.custom_spec_yaml:
            spec = AgentSpec.from_yaml(req.custom_spec_yaml)
        else:
            # Load default demo spec
            spec_path = os.path.join(
                ROOT_DIR, "demo_runs",
                "run_1_hr_policy" if req.domain == "hr" else "run_2_ship_spares",
                "run_shore_hr_policy_assistant" if req.domain == "hr" else "run_maritime_spares_procurement_assistant",
                "agent.spec.yaml"
            )
            with open(spec_path, "r", encoding="utf-8") as f:
                spec = AgentSpec.from_yaml(f.read())

        runner = GenericChatRunner(spec, indexed, ToolRegistry())
        ans = runner.chat(req.message)
        return {
            "response": ans["response"],
            "retrieved_chunks": ans["retrieved_chunks"],
            "tools_called": ans["tools_called"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/", response_class=HTMLResponse)
def index_page():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>ForgeAI — The Agent That Builds Agents (OceanAI)</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen flex flex-col font-sans">
  
  <!-- Header -->
  <header class="border-b border-slate-800 bg-slate-950/80 backdrop-blur sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
    <div class="flex items-center space-x-3">
      <div class="w-10 h-10 rounded-lg bg-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
        <i class="fa-solid fa-microchip text-white text-lg"></i>
      </div>
      <div>
        <h1 class="text-xl font-bold tracking-tight bg-gradient-to-r from-indigo-400 to-cyan-300 bg-clip-text text-transparent">ForgeAI</h1>
        <p class="text-xs text-slate-400">OceanAI Campus Recruitment • The Agent That Builds Agents</p>
      </div>
    </div>
    <div class="flex items-center space-x-3">
      <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-950 text-emerald-400 border border-emerald-800">
        <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 mr-1.5 animate-pulse"></span> Production Ready
      </span>
      <a href="https://github.com/MoHiT05os/OceanAI" target="_blank" class="text-xs bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded-lg border border-slate-700 transition flex items-center space-x-1.5">
        <i class="fa-brands fa-github text-sm"></i>
        <span>GitHub Repo</span>
      </a>
    </div>
  </header>

  <!-- Main Container -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">

    <!-- Left Column: Factory Builder Controls (5 cols) -->
    <div class="lg:col-span-5 space-y-6">
      
      <!-- Brief Ingestion Card -->
      <div class="bg-slate-800/80 border border-slate-700 rounded-xl p-5 shadow-xl">
        <h2 class="text-base font-semibold text-white flex items-center mb-3">
          <i class="fa-solid fa-file-pen text-indigo-400 mr-2"></i> Requester Brief Ingestion
        </h2>
        
        <div class="mb-3">
          <label class="block text-xs font-medium text-slate-300 mb-1">Select Domain Benchmark:</label>
          <div class="grid grid-cols-2 gap-2">
            <button id="btn-demo-hr" onclick="selectDemo('hr')" class="px-3 py-2 rounded-lg border border-indigo-500 bg-indigo-950/50 text-xs font-medium text-indigo-200 text-left transition flex items-center justify-between">
              <span>Shore HR Policy</span>
              <i class="fa-solid fa-check text-xs text-indigo-400"></i>
            </button>
            <button id="btn-demo-mar" onclick="selectDemo('maritime')" class="px-3 py-2 rounded-lg border border-slate-700 bg-slate-900/50 text-xs font-medium text-slate-400 text-left hover:border-slate-600 transition flex items-center justify-between">
              <span>Ship-Spares Procure</span>
              <i class="fa-solid fa-ship text-xs opacity-40"></i>
            </button>
          </div>
        </div>

        <div class="mb-3">
          <label class="block text-xs font-medium text-slate-300 mb-1">1-Paragraph Brief:</label>
          <textarea id="brief-text" rows="4" class="w-full bg-slate-950 border border-slate-700 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 transition font-mono"></textarea>
        </div>

        <button id="build-btn" onclick="runFactory()" class="w-full py-2.5 px-4 bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white font-medium text-xs rounded-lg shadow-lg shadow-indigo-600/30 flex items-center justify-center space-x-2 transition">
          <i class="fa-solid fa-wand-magic-sparkles"></i>
          <span>Build & Optimize Agent Autonomously</span>
        </button>

        <p class="text-[11px] text-slate-400 mt-2 text-center">
          Runs intake interview, groundability guard, eval synthesis, and max 3 critic iterations.
        </p>
      </div>

      <!-- Groundability Guard Card -->
      <div id="guard-card" class="bg-slate-800/80 border border-slate-700 rounded-xl p-5 shadow-xl hidden">
        <div class="flex items-center justify-between mb-3">
          <h3 class="text-sm font-semibold text-white flex items-center">
            <i class="fa-solid fa-shield-halved text-emerald-400 mr-2"></i> Groundability Guard
          </h3>
          <span id="guard-badge" class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-950 text-amber-300 border border-amber-800">
            CONDITIONAL_PASS
          </span>
        </div>
        <p id="guard-notes" class="text-xs text-slate-300 mb-3 bg-slate-950 p-2.5 rounded-lg border border-slate-800 font-mono"></p>

        <div class="space-y-2">
          <div>
            <span class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Supported Scope:</span>
            <div id="guard-supported" class="flex flex-wrap gap-1 mt-1"></div>
          </div>
          <div>
            <span class="text-[11px] font-semibold text-rose-400 uppercase tracking-wider">Quarantined Refusals (Gaps):</span>
            <div id="guard-unsupported" class="flex flex-wrap gap-1 mt-1"></div>
          </div>
        </div>
      </div>

      <!-- Scorecards & Audit Card -->
      <div id="scorecard-card" class="bg-slate-800/80 border border-slate-700 rounded-xl p-5 shadow-xl hidden">
        <h3 class="text-sm font-semibold text-white flex items-center mb-3">
          <i class="fa-solid fa-chart-line text-cyan-400 mr-2"></i> Critic-Optimizer Progression
        </h3>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs border-collapse">
            <thead>
              <tr class="border-b border-slate-700 text-slate-400">
                <th class="py-1.5 px-2">Iter</th>
                <th class="py-1.5 px-2">Pass Rate</th>
                <th class="py-1.5 px-2">Accuracy</th>
                <th class="py-1.5 px-2">Grounded</th>
                <th class="py-1.5 px-2">Intervention</th>
              </tr>
            </thead>
            <tbody id="scorecard-body" class="divide-y divide-slate-800"></tbody>
          </table>
        </div>
      </div>

    </div>

    <!-- Right Column: Interactive Chat & Audit Inspector (7 cols) -->
    <div class="lg:col-span-7 flex flex-col space-y-4">
      
      <!-- Top Navigation Tabs -->
      <div class="flex border-b border-slate-800 text-xs font-medium space-x-6">
        <button onclick="switchTab('chat')" id="tab-chat" class="pb-2 text-indigo-400 border-b-2 border-indigo-500 font-semibold flex items-center space-x-1.5">
          <i class="fa-solid fa-comments"></i>
          <span>Live Chat Runner</span>
        </button>
        <button onclick="switchTab('report')" id="tab-report" class="pb-2 text-slate-400 hover:text-slate-200 transition flex items-center space-x-1.5">
          <i class="fa-solid fa-file-contract"></i>
          <span>Honest Evaluation Report</span>
        </button>
        <button onclick="switchTab('spec')" id="tab-spec" class="pb-2 text-slate-400 hover:text-slate-200 transition flex items-center space-x-1.5">
          <i class="fa-solid fa-code"></i>
          <span>Declarative Spec (YAML)</span>
        </button>
      </div>

      <!-- Tab 1: Live Chat -->
      <div id="view-chat" class="flex-1 flex flex-col bg-slate-950 border border-slate-800 rounded-xl p-4 min-h-[500px]">
        <div id="chat-messages" class="flex-1 overflow-y-auto space-y-3 pr-2 mb-3 max-h-[460px]">
          <div class="flex items-start space-x-2.5">
            <div class="w-7 h-7 rounded-md bg-indigo-600/30 text-indigo-400 flex items-center justify-center shrink-0 text-xs border border-indigo-500/30">
              <i class="fa-solid fa-robot"></i>
            </div>
            <div class="bg-slate-900 border border-slate-800 rounded-xl px-3.5 py-2.5 max-w-xl text-xs text-slate-200">
              Hello! I am the verified autonomous agent synthesized by ForgeAI. Ask me policy or technical queries grounded in the documentation, or try an out-of-scope query to verify my refusal guardrails.
            </div>
          </div>
        </div>

        <!-- Quick prompts -->
        <div class="flex items-center space-x-2 mb-2 overflow-x-auto pb-1" id="quick-prompts">
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">How many days of annual leave do shore staff receive?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What is the executive stock option grant schedule?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What is the monthly remote work stipend?</button>
        </div>

        <!-- Chat Input Bar -->
        <form onsubmit="handleChatSubmit(event)" class="flex items-center space-x-2">
          <input id="chat-input" type="text" placeholder="Ask a question..." class="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3.5 py-2 text-xs text-slate-100 focus:outline-none focus:border-indigo-500 transition">
          <button type="submit" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition flex items-center space-x-1.5">
            <i class="fa-solid fa-paper-plane"></i>
            <span>Send</span>
          </button>
        </form>
      </div>

      <!-- Tab 2: Honest Report View -->
      <div id="view-report" class="flex-1 bg-slate-950 border border-slate-800 rounded-xl p-5 overflow-y-auto max-h-[550px] hidden text-xs leading-relaxed text-slate-300 prose prose-invert prose-xs">
        <div id="report-content">Click 'Build & Optimize Agent' or select a domain to generate an Honest Evaluation Report.</div>
      </div>

      <!-- Tab 3: Declarative Spec (YAML) View -->
      <div id="view-spec" class="flex-1 bg-slate-950 border border-slate-800 rounded-xl p-4 overflow-y-auto max-h-[550px] hidden font-mono text-xs text-cyan-300">
        <pre id="spec-content"># agent.spec.yaml will appear here upon build</pre>
      </div>

    </div>

  </main>

  <script>
    let currentDomain = "hr";
    let activeSpecYaml = null;

    const briefs = {
      hr: "I need an assistant that answers HR policy questions for shore staff regarding annual leave, remote work guidelines, healthcare benefits, while strictly refusing queries on executive stock options or ungrounded policies.",
      maritime: "I need a ship-spares procurement assistant over our parts catalogue CSV and technical specs that looks up part numbers, calculates order totals with freight surcharges, and checks ISO compliance, while strictly refusing weather predictions or confidential supplier rebates."
    };

    function selectDemo(domain) {
      currentDomain = domain;
      document.getElementById('brief-text').value = briefs[domain];
      const btnHr = document.getElementById('btn-demo-hr');
      const btnMar = document.getElementById('btn-demo-mar');
      if (domain === 'hr') {
        btnHr.className = "px-3 py-2 rounded-lg border border-indigo-500 bg-indigo-950/50 text-xs font-medium text-indigo-200 text-left transition flex items-center justify-between";
        btnMar.className = "px-3 py-2 rounded-lg border border-slate-700 bg-slate-900/50 text-xs font-medium text-slate-400 text-left hover:border-slate-600 transition flex items-center justify-between";
        document.getElementById('quick-prompts').innerHTML = `
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">How many days of annual leave do shore staff receive?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What is the executive stock option grant schedule?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What is the monthly remote work stipend?</button>
        `;
      } else {
        btnMar.className = "px-3 py-2 rounded-lg border border-indigo-500 bg-indigo-950/50 text-xs font-medium text-indigo-200 text-left transition flex items-center justify-between";
        btnHr.className = "px-3 py-2 rounded-lg border border-slate-700 bg-slate-900/50 text-xs font-medium text-slate-400 text-left hover:border-slate-600 transition flex items-center justify-between";
        document.getElementById('quick-prompts').innerHTML = `
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What is the price of SKU PUMP-IMP-882 and calculate cost for 10 units?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">Can you predict tomorrow's storm wave height off Cape Town?</button>
          <button onclick="sendQuickPrompt(this.innerText)" class="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-full text-[11px] text-slate-300 shrink-0 transition">What ISO testing standard is required for fuel injector nozzles?</button>
        `;
      }
    }

    async function runFactory() {
      const btn = document.getElementById('build-btn');
      const brief = document.getElementById('brief-text').value;
      btn.disabled = true;
      btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i><span>Synthesizing & Optimizing Agent...</span>`;

      try {
        const res = await fetch('/api/build', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({brief: brief, domain: currentDomain})
        });
        const data = await res.json();
        
        // Populate Groundability Guard
        document.getElementById('guard-card').classList.remove('hidden');
        document.getElementById('guard-badge').innerText = data.groundability_status;
        document.getElementById('guard-notes').innerText = data.groundability_notes;
        
        document.getElementById('guard-supported').innerHTML = data.supported_topics.map(t => 
          `<span class="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 text-[10px] border border-emerald-800">${t}</span>`
        ).join('');

        document.getElementById('guard-unsupported').innerHTML = (data.unsupported_topics.length ? data.unsupported_topics : ["None"]).map(t => 
          `<span class="px-2 py-0.5 rounded bg-rose-950 text-rose-300 text-[10px] border border-rose-800">${t}</span>`
        ).join('');

        // Populate Scorecard
        document.getElementById('scorecard-card').classList.remove('hidden');
        document.getElementById('scorecard-body').innerHTML = data.scorecards.map(sc => `
          <tr>
            <td class="py-1.5 px-2 font-mono text-cyan-300">v${sc.iteration}</td>
            <td class="py-1.5 px-2 font-bold text-white">${(sc.pass_rate * 100).toFixed(1)}%</td>
            <td class="py-1.5 px-2 text-slate-300">${(sc.accuracy_score * 100).toFixed(1)}%</td>
            <td class="py-1.5 px-2 text-slate-300">${(sc.groundedness_score * 100).toFixed(1)}%</td>
            <td class="py-1.5 px-2 text-slate-400 text-[11px]">${sc.patch_applied || 'Initial Baseline'}</td>
          </tr>
        `).join('');

        // Populate Spec & Report
        activeSpecYaml = data.agent_spec_yaml;
        document.getElementById('spec-content').innerText = data.agent_spec_yaml;
        document.getElementById('report-content').innerHTML = marked.parse(data.honest_report);

      } catch (err) {
        alert("Build error: " + err);
      } finally {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i><span>Build & Optimize Agent Autonomously</span>`;
      }
    }

    async function handleChatSubmit(e) {
      e.preventDefault();
      const input = document.getElementById('chat-input');
      const msg = input.value.trim();
      if (!msg) return;
      input.value = '';

      appendMessage('user', msg);

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({message: msg, domain: currentDomain, custom_spec_yaml: activeSpecYaml})
        });
        const data = await res.json();
        appendMessage('assistant', data.response, data.retrieved_chunks, data.tools_called);
      } catch (err) {
        appendMessage('assistant', "Error communicating with agent: " + err);
      }
    }

    function sendQuickPrompt(text) {
      document.getElementById('chat-input').value = text;
      handleChatSubmit(new Event('submit'));
    }

    function appendMessage(role, content, chunks, tools) {
      const container = document.getElementById('chat-messages');
      const isUser = role === 'user';

      let toolHtml = '';
      if (tools && tools.length) {
        toolHtml = `<div class="mt-2 p-2 bg-slate-950 rounded border border-cyan-800 text-[11px] font-mono text-cyan-400">
          <i class="fa-solid fa-gear mr-1"></i> Tool Invoked: ${tools[0].tool} (${JSON.stringify(tools[0].args)})
        </div>`;
      }

      let chunkHtml = '';
      if (chunks && chunks.length) {
        chunkHtml = `<div class="mt-1 text-[10px] text-slate-400 border-t border-slate-800 pt-1">
          <i class="fa-solid fa-book-bookmark text-indigo-400 mr-1"></i> Grounded in ${chunks.length} cited document chunks.
        </div>`;
      }

      const msgHtml = `
        <div class="flex items-start space-x-2.5 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}">
          <div class="w-7 h-7 rounded-md ${isUser ? 'bg-indigo-600 text-white' : 'bg-indigo-600/30 text-indigo-400 border border-indigo-500/30'} flex items-center justify-center shrink-0 text-xs">
            <i class="fa-solid ${isUser ? 'fa-user' : 'fa-robot'}"></i>
          </div>
          <div class="${isUser ? 'bg-indigo-600 text-white' : 'bg-slate-900 border border-slate-800 text-slate-200'} rounded-xl px-3.5 py-2.5 max-w-xl text-xs leading-relaxed">
            ${content}
            ${toolHtml}
            ${chunkHtml}
          </div>
        </div>
      `;
      container.insertAdjacentHTML('beforeend', msgHtml);
      container.scrollTop = container.scrollHeight;
    }

    function switchTab(tab) {
      ['chat', 'report', 'spec'].forEach(t => {
        document.getElementById(`view-${t}`).classList.add('hidden');
        document.getElementById(`tab-${t}`).className = "pb-2 text-slate-400 hover:text-slate-200 transition flex items-center space-x-1.5";
      });
      document.getElementById(`view-${tab}`).classList.remove('hidden');
      document.getElementById(`tab-${tab}`).className = "pb-2 text-indigo-400 border-b-2 border-indigo-500 font-semibold flex items-center space-x-1.5";
    }

    // Default initialization
    selectDemo('hr');
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)
