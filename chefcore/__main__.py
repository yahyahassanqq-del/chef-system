"""Portable command-line interface."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import discussion, tasks
from .gate import Gate, project_file
from .router import route


def json_object(raw):
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def run(args):
    root = Path(args.root).resolve(strict=True)
    gate = Gate(root)
    action = args.action
    if action == "init":
        return {"root": str(root), "version":"0.4.0", "evidence":str(gate.db)}
    if action == "plan":
        signals = json_object(args.signals)
        signals["affected_files"] = len(set(args.file))
        if "policy" in signals:
            raise ValueError("Use the project policy file")
        policy = {}
        name = "chef-policy.json"
        files = list(args.file)
        if (root/name).exists() or (root/name).is_symlink():
            policy = json_object(project_file(root,name).read_text(encoding="utf-8-sig"))
            if set(policy) - {"reviewers","human","commands","roles","mode_roles","profile"}:
                raise ValueError("Unknown project policy field")
            if name not in files:
                files.append(name)
        if (not isinstance(policy.get("reviewers",[]),list) or
            not all(isinstance(role,str) and role.strip() for role in policy.get("reviewers",[])) or
            type(policy.get("human",False)) is not bool or not isinstance(policy.get("commands",{}),dict) or
            not all(isinstance(policy.get(k,{}),dict) for k in ("roles","mode_roles"))):
            raise ValueError("Malformed project policy")
        decision = route(args.text,args.mode,policy=policy,**signals)
        commands = json_object(args.command_json)
        for key, argv in policy.get("commands",{}).items():
            if key in commands and commands[key] != argv:
                raise ValueError("Project command conflict")
            commands[key] = argv
        reviewers = set(args.reviewer) | set(policy.get("reviewers",[]))
        if decision["mode"] in {"AUDIT","DEEP"}:
            reviewers.update(["Quality Chef", "Devil's Advocate"])
        financial = decision["requires_risk_review"]
        if financial:
            reviewers.update(["Risk Inspector","Quality Chef"])
        plan = gate.plan(args.task,files,commands,reviewers,
                         human=bool(policy.get("human") or args.human or financial),
                         advisory=decision["mode"]=="RESEARCH", authors=args.author or ["coordinator"],
                         policy_binding=policy, routing=decision)
        return plan
    if action == "verify":
        return gate.verify(args.task)
    if action == "test":
        return gate.test(args.task,args.name,args.authorize)
    if action == "review":
        return gate.review(args.task,args.role,args.reviewer,args.decision)
    if action == "finding":
        return gate.finding(args.task,args.id,args.severity,args.detail,args.resolved)
    if action == "authorize":
        return gate.authorize(args.task,args.confirm)
    history = gate.history(args.task)
    if not history:
        raise ValueError("Unknown task")
    if args.detail:
        return history
    plan = next((e["data"] for e in history if e["kind"]=="plan"),{})
    verdict = gate.verify(args.task)
    return {"task":args.task,"mode":(plan.get("routing") or {}).get("mode"),"roles":(plan.get("routing") or {}).get("roles",[]),"files":plan.get("files",[]),
            "events":len(history),"recent":[e["kind"] for e in history[-5:]],**verdict}


def parser():
    p = argparse.ArgumentParser(prog="chef")
    p.add_argument("--root",default=".",help="Authorized project directory")
    subs = p.add_subparsers(dest="action",required=True)
    from . import escalate, native, revision
    escalate.register(subs)
    native.register(subs)
    revision.register(subs)
    discussion.register(subs)
    tasks.register(subs)
    subs.add_parser("init")
    plan = subs.add_parser("plan")
    plan.add_argument("task")
    plan.add_argument("text")
    plan.add_argument("--mode",default="AUTO",type=str.upper)
    plan.add_argument("--signals",default="{}",help="JSON routing signals")
    plan.add_argument("--file",action="append",required=True)
    plan.add_argument("--command-json",default="{}",help="Object mapping check names to argv arrays")
    plan.add_argument("--reviewer",action="append",default=[])
    plan.add_argument("--author",action="append")
    plan.add_argument("--human",action="store_true")
    for name in ("verify","test","review","authorize","finding","status"):
        cmd = subs.add_parser(name)
        cmd.add_argument("task")
        if name == "test":
            cmd.add_argument("name")
            cmd.add_argument("--authorize",action="store_true")
        elif name == "review":
            for key in ("role","reviewer","decision"):
                cmd.add_argument(key)
        elif name == "finding":
            for key in ("id","severity","detail"):
                cmd.add_argument(key)
            cmd.add_argument("--resolved",action="store_true")
        elif name == "authorize":
            cmd.add_argument("--confirm",action="store_true")
        elif name == "status":
            cmd.add_argument("--detail",action="store_true")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = getattr(args,"func",run)(args)
        print(json.dumps(result,indent=2,default=str))
        if args.action=="verify" and result["verdict"] not in {"APPROVED","ADVISORY"}:
            return 2
        if args.action=="test" and (result["exit"] != 0 or not result["stable"]):
            return 2
        return 0
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as exc:
        print(str(exc),file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

