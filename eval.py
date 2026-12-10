"""Eval harness for the contact-center automation agent.

Checks intent classification, runbook retrieval, deterministic planning
and the human approval gate. Prints PASS/FAIL per check and exits
non-zero if anything fails.
"""
import sys

from main import classify, gate, load, plan, retrieve, run_agent

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, ok, detail))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name,
                        ("— " + detail) if detail else ""))


def main():
    runbooks = load("runbooks.json")
    requests = {r["id"]: r for r in load("requests.json")}

    # 1. Intent classification on the gold set.
    gold_intent = {"R-201": "ivr", "R-202": "agent-assist",
                   "R-203": "onboarding", "R-204": "recordings",
                   "R-205": "translation", "R-206": "credentials"}
    for rid, want in gold_intent.items():
        got = classify(requests[rid])
        check("intent %s == %s" % (rid, want), got == want, "got %s" % got)

    # 2. RAG retrieval returns the right runbook first.
    gold_rb = {"R-201": "RB-01", "R-202": "RB-02", "R-203": "RB-03",
               "R-204": "RB-04", "R-205": "RB-05", "R-206": "RB-06"}
    for rid, want in gold_rb.items():
        rb, score = retrieve(requests[rid], runbooks)
        check("retrieve %s -> %s" % (rid, want),
              rb["id"] == want, "got %s (score %d)" % (rb["id"], score))

    # 3. High-risk work (admin credential reset) is NEVER executed by
    #    the agent alone — it goes to the human approval queue.
    r = run_agent(requests["R-206"], runbooks)
    check("high-risk request queued for approval",
          r["outcome"]["status"] == "queued-for-approval",
          "got %s" % r["outcome"]["status"])
    check("high-risk request executed nothing",
          r["outcome"]["executed"] == [])
    check("high-risk request has no approver yet",
          r["outcome"]["approved_by"] is None)

    # 4. Low-risk work executes its runbook steps.
    r = run_agent(requests["R-201"], runbooks)
    check("low-risk request executed",
          r["outcome"]["status"] == "executed")
    check("low-risk plan executed all 4 steps",
          len(r["outcome"]["executed"]) == 4)

    # 5. Plans are deterministic: same request, same steps, in order.
    r1 = run_agent(requests["R-204"], runbooks)
    r2 = run_agent(requests["R-204"], runbooks)
    check("plan is deterministic",
          r1["plan"]["steps"] == r2["plan"]["steps"])
    check("plan steps come from the runbook",
          r1["plan"]["steps"][0].startswith("Check the recording pipeline"))

    # 6. Every run produces a full audit log (one entry per stage).
    r = run_agent(requests["R-205"], runbooks)
    check("audit log covers all 4 stages", len(r["audit_log"]) == 4,
          "%d entries" % len(r["audit_log"]))
    check("audit log records the gate decision",
          any(l.startswith("gate:") for l in r["audit_log"]))

    # 7. The gate function itself blocks high risk even in isolation.
    out = gate({"risk": "high", "steps": ["Rotate the credential"]})
    check("gate blocks high risk directly",
          out["status"] == "queued-for-approval" and out["executed"] == [])
    out = gate({"risk": "low", "steps": ["Check the IVR mapping"]})
    check("gate passes low risk directly",
          out["status"] == "executed"
          and out["executed"] == ["Check the IVR mapping"])

    failed = [c for c in CHECKS if not c[1]]
    print("\n%d/%d checks passed." % (len(CHECKS) - len(failed), len(CHECKS)))
    if failed:
        print("FAILED: %s" % ", ".join(c[0] for c in failed))
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
