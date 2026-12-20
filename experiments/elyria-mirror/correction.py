"""Elyria correction carryover experiment. Synthetic, single-operator CLI."""
import argparse
import json
from pathlib import Path
from elyria import answer, make_panel

PANEL = make_panel(43217)
CARD = "E03"
FIELDS = ("food", "souvenir", "activity", "boat")
BRANCHES = ("mirror-a", "mirror-b")
BASE = dict(answer(PANEL, CARD, FIELDS[:3]), boat=None)
REFERENCE = "Elyria trip reference / souvenir entry"
CHANGE = {"field":"souvenir","before":"a wooden compass","after":"a clay compass",
          "source":REFERENCE,"revision":1}

def save_new(path, data):
    with path.open("x", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2)+"\n")

def init(path):
    path.mkdir(exist_ok=False)
    for branch in BRANCHES:
        save_new(path/(branch+".json"),{"schema":1,"branch":branch,"base":BASE})

def base(path, branch):
    got = json.loads((path/(branch+".json")).read_text(encoding="utf-8"))
    if got != {"schema":1,"branch":branch,"base":BASE}:
        raise ValueError("Unexpected branch or base; refusing to read this as an Elyria fixture")
    return dict(got["base"])

def apply(path, branch, source, before, after):
    if source!=REFERENCE or before!=CHANGE["before"] or after!=CHANGE["after"]:
        raise ValueError("Correction does not match the scoped fictional reference")
    if base(path,branch)["souvenir"]!=before:
        raise ValueError("Unexpected prior souvenir")
    save_new(path/(branch+".correction.json"),{**CHANGE,"branch":branch})

def retell(path, branch):
    facts=base(path,branch)
    event=path/(branch+".correction.json")
    if not event.exists():
        revision=0
    else:
        logged=json.loads(event.read_text(encoding="utf-8"))
        if logged!={**CHANGE,"branch":branch} or facts["souvenir"]!=logged["before"]:
            raise ValueError("Wrong source, branch, or revision")
        facts[logged["field"]]=logged["after"]
        revision=logged["revision"]
    assert facts["boat"] is None
    return {"branch":branch,"revision":revision,"facts":facts,
            "retelling":f'We ate {facts["food"]} and {facts["activity"]}. '
              f'I brought back {facts["souvenir"]}. I cannot say whether we took a boat ride.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("init","correct","retell"):
        cmd=sub.add_parser(name)
        cmd.add_argument("directory",type=Path)
        if name!="init":cmd.add_argument("branch",choices=BRANCHES)
        if name=="correct":
            cmd.add_argument("--source",required=True);cmd.add_argument("--before",required=True)
            cmd.add_argument("--after",required=True)
    a=p.parse_args()
    if a.command=="init":init(a.directory)
    elif a.command=="correct":apply(a.directory,a.branch,a.source,a.before,a.after)
    else:print(json.dumps(retell(a.directory,a.branch),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
