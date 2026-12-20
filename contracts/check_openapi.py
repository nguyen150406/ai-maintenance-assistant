"""Check docs/03-api/openapi.yaml: every $ref resolves and every example validates against its schema.

Usage: python contracts/check_openapi.py docs/03-api/openapi.yaml
Requires: pyyaml, jsonschema>=4.18. Complements (does not replace) `redocly lint` (AMA-32).
"""
import sys, json, yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
doc = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
URI = "urn:oas"
reg = Registry().with_resource(URI, Resource.from_contents(doc, default_specification=__import__("referencing.jsonschema").jsonschema.DRAFT202012))
errs = 0
def walk(n, path=""):
    global errs
    if isinstance(n, dict):
        r = n.get("$ref")
        if isinstance(r, str):
            cur = doc
            for p in r[2:].split("/"):
                if p not in cur: print("BROKEN REF", path, r); errs += 1; break
                cur = cur[p]
        for k, v in n.items(): walk(v, f"{path}/{k}")
    elif isinstance(n, list):
        for i, v in enumerate(n): walk(v, f"{path}/{i}")
walk(doc)
def check(schema, value, where):
    global errs
    v = Draft202012Validator({"$ref": URI + schema["$ref"]} if "$ref" in schema else schema, registry=reg)
    for e in v.iter_errors(value):
        print("EXAMPLE FAIL", where, list(e.absolute_path), e.message[:150]); errs += 1
comps = doc["components"]
for p, item in doc["paths"].items():
    for m, op in item.items():
        if not isinstance(op, dict) or "responses" not in op and "requestBody" not in op: continue
        bodies = [("req", op.get("requestBody", {}))] + [(c, r) for c, r in op.get("responses", {}).items()]
        for c, b in bodies:
            if "$ref" in b: b = comps["responses"][b["$ref"].split("/")[-1]]
            for mt, media in b.get("content", {}).items():
                sch = media.get("schema")
                exs = list(media.get("examples", {}).values())
                if "example" in media: exs.append({"value": media["example"]})
                for ex in exs:
                    if "$ref" in ex: ex = comps["examples"][ex["$ref"].split("/")[-1]]
                    check(sch, ex["value"], f"{m.upper()} {p} {c}")
print("errors:", errs); sys.exit(1 if errs else 0)
