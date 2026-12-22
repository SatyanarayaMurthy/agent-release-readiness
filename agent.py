from agent_core import Tool, execute, tokens, require_rows, number
from pathlib import Path
import argparse, json


def test_review(s):
    rows=require_rows(s["input"],"tests",["name","status"]);return {"failed":[r["name"] for r in rows if r["status"]!="pass"]}
def security_review(s):
    rows=s["input"]["findings"]
    if not isinstance(rows,list) or any(not isinstance(r,dict) or not {"id","severity","resolved"}<=r.keys() or not isinstance(r["resolved"],bool) for r in rows):raise ValueError("Findings must contain id, severity and boolean resolution")
    return {"blockers":[r["id"] for r in rows if r["severity"] in ("critical","high") and not r["resolved"]]}
def change_review(s):
    rows=require_rows(s["input"],"changes",["path","kind"])
    if not isinstance(s["input"]["rollback_tested"],bool):raise ValueError("rollback_tested must be boolean")
    return {"migration":any(r["kind"]=="migration" for r in rows),"rollback_tested":bool(s["input"]["rollback_tested"])}
def gate(s):
    reasons=[]
    if s["test_review"]["failed"]:reasons.append("Required tests not passing")
    if s["security_review"]["blockers"]:reasons.append("Unresolved high-severity findings")
    if s["change_review"]["migration"] and not s["change_review"]["rollback_tested"]:reasons.append("Migration rollback untested")
    return {"recommendation":"NO_GO" if reasons else "READY_FOR_HUMAN_REVIEW","reasons":reasons}
def packet(s):
    return {"decision":s["gate"],"deployment_executed":False,"reviewers":["test","security","change"]}
TOOLS=[Tool("test_review","Review required tests",("input",),test_review),Tool("security_review","Review supplied findings",("input",),security_review),Tool("change_review","Review migration and rollback",("input",),change_review),Tool("gate","Aggregate release blockers",("test_review","security_review","change_review"),gate),Tool("packet","Create approval packet",("gate",),packet)]

GOAL='Combine independent test, security and change-risk reviewers, generate a traceable go/no-go recommendation.'

ROOT=Path(__file__).resolve().parent
DEMO=json.loads((ROOT/"demo.json").read_text())
def run(case=DEMO,model=None,budget=12,planner=None):
    return execute(case,TOOLS,GOAL,model,budget,planner)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=GOAL)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--model",help="Optional installed local Ollama model; no cloud calls")
    parser.add_argument("--budget",type=int,default=12)
    parser.add_argument("--out",type=Path,default=Path("output/result.json"))
    args=parser.parse_args()
    result=run(json.loads(args.input.read_text()) if args.input else DEMO,args.model,args.budget)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print(result["status"],"—",len(result["trace"]),"tool calls")
    raise SystemExit(0 if result["status"]=="complete" else 1)
