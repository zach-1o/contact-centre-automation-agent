"""Contact-center automation agent.

Automates service-desk work for a cloud contact center (Amazon Connect
+ AWS):
intent classification, RAG over runbooks, deterministic action planning,
and a human approval gate for risky steps.

Pipeline:

    classify -> retrieve runbook (RAG) -> plan -> gate -> execute
       gate: low/medium risk -> execute the safe steps (simulated)
             high risk       -> human approval queue (nothing executed)

Stdlib-only Python, no API keys. A deterministic mock stands in where a
real LLM API would plug in (marked LLM_SEAM); swap that function for an
OpenAI/Bedrock call and nothing else changes.

Run:  python3 main.py     # demo on data/requests.json
      python3 eval.py     # checks and pass/fail report
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
STOP = set("the a an and or of to in on for with is it i we need please".split())

# ---------------------------------------------------------------- LLM seam
def llm_seam(prompt):
    """Deterministic stand-in for an LLM call. Replace with a real
    LLM API call (OpenAI / Amazon Bedrock) — same input, same output."""
    text = prompt.lower()
    if any(w in text for w in ("ivr", "greeting", "language", "prompt")):
        return "ivr"
    if any(w in text for w in ("agent assist", "suggest", "chat console")):
        return "agent-assist"
    if any(w in text for w in ("onboard", "new agent")):
        return "onboarding"
    if any(w in text for w in ("recording", "s3", "compliance")):
        return "recordings"
    if any(w in text for w in ("translation", "transcript", "timeout")):
        return "translation"
    if any(w in text for w in ("password", "admin", "credential")):
        return "credentials"
    return "general"

# ---------------------------------------------------------------- pipeline
def classify(request):
    return llm_seam(request["text"])

def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP

def retrieve(request, runbooks):
    """RAG: rank runbooks by tag/word overlap with the request."""
    words = tokenize(request["text"])
    scored = []
    for rb in runbooks:
        tags = set(t.lower() for t in rb["tags"])
        body_words = tokenize(rb["title"] + " " + rb["body"])
        score = len(words & tags) * 2 + len(words & body_words)
        scored.append((rb, score))
    scored.sort(key=lambda p: -p[1])
    return scored[0]

def plan(request, runbook):
    """Deterministic action plan copied from the retrieved runbook —
    no LLM in the planning path, so the plan is auditable."""
    return {"runbook": runbook["id"], "risk": runbook["risk"],
            "steps": list(runbook["steps"])}

def gate(action_plan):
    """Human approval gate: high-risk plans are never executed by the
    agent alone."""
    if action_plan["risk"] == "high":
        return {"status": "queued-for-approval", "executed": [],
                "approved_by": None}
    return {"status": "executed", "executed": action_plan["steps"],
            "approved_by": "agent (low/medium risk, runbook-approved)"}

def run_agent(request, runbooks):
    log = []
    intent = classify(request)
    log.append("classify: intent=%s" % intent)
    rb, score = retrieve(request, runbooks)
    log.append("retrieve: runbook=%s score=%d" % (rb["id"], score))
    action_plan = plan(request, rb)
    log.append("plan: %d steps from %s (risk=%s)"
               % (len(action_plan["steps"]), rb["id"], rb["risk"]))
    outcome = gate(action_plan)
    log.append("gate: status=%s" % outcome["status"])
    return {"request": request["id"], "intent": intent,
            "runbook": rb["id"], "risk": rb["risk"],
            "plan": action_plan, "outcome": outcome, "audit_log": log}

def load(name):
    with open(os.path.join(BASE, "data", name)) as f:
        return json.load(f)

def main():
    requests = load("requests.json")
    runbooks = load("runbooks.json")
    for req in requests:
        r = run_agent(req, runbooks)
        print("== %s (%s) -> %s [runbook %s, risk %s]" % (
            r["request"], r["intent"], r["outcome"]["status"],
            r["runbook"], r["risk"]))
        for step in r["plan"]["steps"]:
            mark = "done" if step in r["outcome"]["executed"] else "held"
            print("   [%s] %s" % (mark, step))
        for line in r["audit_log"]:
            print("   log: %s" % line)

if __name__ == "__main__":
    main()
