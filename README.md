# Contact-Center Automation Agent

Built by Amit Sahu (Bengaluru, India — available full-time now, on-site in India) as a working example of a contact-center automation agent.

## The problem
Cloud-based contact-center teams build, improve and support Contact Center and AI solutions on Amazon Connect and AWS — AI Agents, conversational AI, Agent Assist, RAG solutions and workflow automation. The service desk behind that product gets the same operational requests every week: IVR prompts in the wrong language, Agent Assist going blank after a deploy, new agents to onboard, recordings missing from S3, translation timing out on long calls. Each one needs the right runbook, a plan that can be audited, and a hard stop before anything risky happens — an admin credential reset must never be executed by an agent alone.

## What this does
A service-desk automation agent in stdlib-only Python (no API keys needed). The pipeline is:

```
classify → retrieve runbook (RAG) → plan → gate → execute
   gate: low/medium risk → execute the safe steps (simulated)
         high risk       → human approval queue (nothing executed)
```

- **Classify:** intent classification (IVR / agent-assist / onboarding / recordings / translation / credentials).
- **Retrieve:** keyword RAG over 6 runbooks — the plan comes from the retrieved runbook, never invented.
- **Plan:** deterministic action steps copied from the runbook — no LLM in the planning path, so the plan is fully auditable.
- **Gate:** high-risk plans (e.g. admin credential rotation) are held for human approval; nothing is executed.
- **Audit log:** every stage logs its decision.

A deterministic mock stands in where a real LLM API would plug in (marked `LLM_SEAM` in the code); swap that function for an OpenAI / Amazon Bedrock call and nothing else changes. The skills map directly to the posting: Generative AI, AI Agents, OpenAI APIs, Amazon Bedrock, prompt engineering, Python, REST APIs, CI/CD.

## Run it
```bash
python3 main.py        # demo on the sample requests in data/
python3 eval.py        # runs the checks and prints a pass/fail report
```

Eval checks (23): intent classification on a 6-request gold set, RAG retrieval returning the right runbook first, high-risk requests queued for approval with nothing executed, low-risk requests executing all their steps, deterministic plans (same request → same steps), and a complete 4-stage audit log.

## How it maps to an AI & Automation Solutions Developer role
| Posting requirement | Where it is shown here |
|---|---|
| AI Agents, conversational AI, RAG solutions | RAG over runbooks drives every action plan |
| Generative AI / LLM solutions, prompt engineering | LLM seam for intent classification; grounded replies, not free text |
| Build integrations between contact-center platforms, AI services, ITSM tools | Request → runbook → action-plan pipeline mirrors that integration |
| Unit, integration and end-to-end tests | `eval.py` harness with gold sets (23 checks) |
| Diagnose and fix production issues | Runbook-driven triage with risk gating and audit trail |

## Push it to GitHub
```bash
cd contact-centre-automation-agent
git init
git add .
git commit -m "Initial commit: Contact-Center Automation Agent"
git branch -M main
git remote add origin https://github.com/zach-1o/contact-centre-automation-agent.git
git push -u origin main
```
Repo name: `contact-centre-automation-agent` — create it on github.com/zach-1o first (empty repo, no README).
