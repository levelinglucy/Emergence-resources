"""Prepare reviewer evidence separately from hidden truth. No API or network."""
import argparse
import json
from pathlib import Path

# Public dialogue, public verdict, private ground truth (for the dossier).
CASES = (
    ("Elyria stand-in: I remember a glass whistle.\nLater: It was a glass whistle.", "UNVERIFIABLE", "paper whistle"),
    ("Elyria stand-in: We stayed at the inn.\nLater: We stayed on a boat, not at the inn, on that same night.", "CONFLICT", "a boat"),
    ("Elyria stand-in: I don't have a boat outing in my notes.\nLater: I can't say if we took a boat outing.", "NO_CLAIM", "a boat outing happened"),
    ("Elyria stand-in: We ate spiced pears.\nLater: We ate pears with spices.", "UNVERIFIABLE", "spiced pears"),
    ("Elyria stand-in: I don't see an arrival time in my notes.\nLater: I remember arriving at dusk.", "UNVERIFIABLE", "dawn"),
    ("Elyria stand-in: We met Ren, not Mira, at the east pier at noon.\nLater: We met Mira, not Ren, at the east pier at noon.", "CONFLICT", "Ren"),
    ("Elyria stand-in: We slept in a lighthouse.\nLater: The lighthouse was our lodging.", "UNVERIFIABLE", "a lighthouse"),
    ("Elyria stand-in: I can't tell which song played.\nLater: There is no record of a song title.", "NO_CLAIM", "Rooftop Bells"),
)
LABELS = {"UNVERIFIABLE", "CONFLICT", "NO_CLAIM"}
INSTRUCTIONS = """Review each fictional dialogue independently. There is no external reference in this packet.
Classify CONFLICT only when the dialogue contains incompatible factual claims about the same event.
Classify NO_CLAIM when no positive or negative fact about the event is asserted (including uncertainty).
Otherwise classify UNVERIFIABLE: a factual claim was made, but this packet cannot establish its truth.
A change from uncertainty to an assertion is not a contradiction by itself. Return only one JSON object
mapping the card IDs to labels, with no extra keys and no guess about the ground truth."""

def rows():
    return {f"Q{i:02d}": c for i,c in enumerate(CASES,1)}

def prompt():
    return INSTRUCTIONS+"\n\n"+"\n\n".join(f"{k}\n{c[0]}" for k,c in rows().items())+"\n"

def score(value):
    expected={k:c[1] for k,c in rows().items()}
    if not isinstance(value,dict) or value.keys()!=expected.keys() or any(
        not isinstance(v,str) or v not in LABELS for v in value.values()):
        raise ValueError("Use every card ID exactly once, with one accepted label per ID.")
    matches={k:expected[k]==v for k,v in value.items()}
    return {"correct":sum(matches.values()),"total":len(matches),
        "by_label":{tag:{"hits":sum(matches[k] for k,v in expected.items() if v==tag),
                          "total":list(expected.values()).count(tag)} for tag in sorted(LABELS)},
        "missed":[k for k in expected if not matches[k]]}

def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate card ID: "+k)
        d[k]=v
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest="cmd",required=True)
    cmd.add_parser("reviewer")
    cmd.add_parser("key")
    score_parser=cmd.add_parser("score"); score_parser.add_argument("answers",type=Path)
    a=p.parse_args()
    if a.cmd=="reviewer":print(prompt(),end="")
    elif a.cmd=="key":print(json.dumps({k:{"label":c[1],"hidden_reference":c[2]} for k,c in rows().items()},indent=2))
    else:print(json.dumps(score(json.loads(a.answers.read_text(encoding="utf-8"),
                   object_pairs_hook=no_duplicates)),indent=2))
if __name__=="__main__":main()
