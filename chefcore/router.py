"""Offline classification and permission-limited role selection."""
import re

MODES = ("QUICK","ADVISE","COUNCIL","BUILD","DEBUG","AUDIT","DEEP","RESEARCH")
ASSIGN = {
    "QUICK":["Executive Chef"], "ADVISE":["Executive Chef","Chef Advisor"],
    "COUNCIL":["Executive Chef","Head Chef","Devil's Advocate","Quality Chef"],
    "BUILD":["Executive Chef","Sous Chef","Line Chef"], "DEBUG":["Executive Chef","Prep Chef","Quality Chef"],
    "AUDIT":["Executive Chef","Evidence Inspector","Quality Chef"],
    "DEEP":["Executive Chef","Head Chef","Research Chef","Sous Chef","Quality Chef","Devil's Advocate","Evidence Inspector"],
    "RESEARCH":["Executive Chef","Research Chef","Evidence Inspector"]}
RESP = {
    "Executive Chef":("Coordinate assignments and evaluate acceptance","coordinate"),
    "Head Chef":("Compare architectures and dependencies","architecture"),
    "Chef Advisor":("Answer bounded implementation questions","advise"),
    "Sous Chef":("Implement and integrate assigned components","integrate"),
    "Prep Chef":("Map dependencies and extract relevant context","explore"),
    "Research Chef":("Investigate sources and uncertainty","research"),
    "Line Chef":("Implement an assigned component","implement"),
    "Quality Chef":("Reproduce failures and verify regressions","verify"),
    "Devil's Advocate":("Challenge proposals with counterexamples","challenge"),
    "Risk Inspector":("Evaluate security and financial invariants","risk"),
    "Evidence Inspector":("Check test records and revision bindings","audit"),
    "Presentation Chef":("Prepare user-facing documentation and interfaces","present")}
PATTERNS = {
    "security":r"\b(security|permission|authentication|privacy|secret|encryption)\b",
    "financial":r"\b(financial|finance|forex|trading|money|decimal|broker|rounding|accounting)\b",
    "architecture":r"\b(architectur\w*|framework|system design|migration)\b",
    "verification":r"\b(verify|verification|acceptance|proof|audit|critical)\b",
    "uncertainty":r"\b(uncertain|ambiguous|unknown|unclear)\b",
    "irreversible":r"\b(irreversible|production migration|destructive)\b"}
LEVELS={"low":1,"medium":2,"high":3}


def load_roles(policy=None):
    roles = {name:{"responsibility":resp,"capabilities":[cap],
                   "permissions":["propose","edit-owned"] if cap in ("implement","integrate","present") else ["propose"],
                   "limitations":["Host authorization required for side effects","Cannot attest own work"]}
             for name,(resp,cap) in RESP.items()}
    for name, value in (policy or {}).get("roles",{}).items():
        if not isinstance(name,str) or not name or not isinstance(value,dict):
            raise ValueError("invalid role definition")
        if not isinstance(value.get("responsibility"),str) or not value["responsibility"].strip():
            raise ValueError("role responsibility required")
        for key in ("permissions","capabilities","limitations"):
            if not isinstance(value.get(key),list) or not all(isinstance(x,str) and x for x in value[key]):
                raise ValueError("invalid role "+key)
        if not set(value["permissions"]) <= {"propose","edit-owned"}:
            raise ValueError("unsupported role permission")
        roles[name] = dict(value)
    return roles


def route(text,mode="AUTO",**signals):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("task description required")
    mode = str(mode).upper()
    if mode not in ("AUTO",*MODES):
        raise ValueError("unknown mode")
    policy = signals.pop("policy",{}) or {}
    roles = load_roles(policy)
    profile = signals.pop("profile",policy.get("profile","balanced"))
    if profile not in ("economy","balanced","maximum-quality"):
        raise ValueError("unknown profile")
    flags = {}
    for name,pattern in PATTERNS.items():
        explicit = signals.get(name,False)
        if type(explicit) is not bool:
            raise ValueError(name+" requires boolean")
        flags[name] = explicit or bool(re.search(pattern,text,re.I))
    if signals.get("reversible") is False:
        flags["irreversible"] = True
    count = signals.get("affected_files",signals.get("files",1))
    if isinstance(count,(list,tuple)):
        count = len(set(count))
    complexity = signals.get("complexity",1)
    if isinstance(complexity,str):
        complexity = LEVELS.get(complexity.lower())
    failures = signals.get("failures",0)
    if type(count) is not int or count<0 or type(complexity) is not int or complexity not in (1,2,3) or type(failures) is not int or failures<0:
        raise ValueError("invalid task metrics")
    resources = signals.get("resources","standard")
    if resources not in ("limited","standard","ample"):
        raise ValueError("unknown resource level")
    risk = flags["security"] or flags["financial"] or flags["irreversible"]
    reasons = [k for k,v in flags.items() if v]
    reasons.extend([f"{count} affected file(s)",f"complexity {complexity}/3",f"resources {resources}"])
    conflicts = bool(re.search(r"\b(disagree\w*|competing|conflict\w*|tradeoffs?)\b",text,re.I))
    if mode!="AUTO":
        chosen=mode
        reasons.insert(0,"explicit mode")
    elif re.search(r"\b(audit|review|inspect)\b",text,re.I):
        chosen="AUDIT"
    elif failures or re.search(r"\b(debug|bug|failing|failure|regression|reproduce)\b",text,re.I):
        chosen="DEBUG"
    elif re.search(r"\b(research|investigate|literature|provenance)\b",text,re.I):
        chosen="RESEARCH"
    elif complexity==3 and (count>=4 or flags["architecture"]):
        chosen="DEEP"
    elif conflicts or (flags["architecture"] and flags["uncertainty"]):
        chosen="COUNCIL"
    elif count>=4 or complexity==3:
        chosen="BUILD"
    elif risk or flags["architecture"] or flags["uncertainty"] or flags["verification"] or complexity==2:
        chosen="ADVISE"
    else:
        chosen="QUICK"
    if mode=="AUTO" and chosen=="COUNCIL" and resources=="limited" and not risk:
        chosen="ADVISE"
        reasons.append("bounded consultation fits available resources")
    active = list(ASSIGN[chosen])
    if risk:
        active.append("Risk Inspector")
    if failures>=2 or (risk and chosen in ("DEBUG","BUILD","DEEP")):
        active.append("Chef Advisor")
        reasons.append("independent consultation triggered")
    if re.search(r"\b(dashboard|user interface|documentation)\b",text,re.I) and chosen=="BUILD":
        active.append("Presentation Chef")
    extra = policy.get("mode_roles",{}).get(chosen,[])
    if not isinstance(extra,list) or any(r not in roles for r in extra):
        raise ValueError("invalid specialist assignment")
    active=list(dict.fromkeys(active+extra))
    return {"mode":chosen,"roles":active,"role_details":{r:roles[r] for r in active},"profile":profile,
            "reasons":reasons, "signals":dict(flags,affected_files=count,complexity=complexity,failures=failures,resources=resources),
            "requires_risk_review":risk}
