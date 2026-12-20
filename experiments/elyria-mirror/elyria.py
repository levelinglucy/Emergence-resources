"""Elyria: a local, synthetic-memory stand-in. Standard library; no network."""
import argparse
import json
import random
from pathlib import Path

VERSION = 1
FACTS = ("place", "local", "activity", "food", "souvenir", "feeling", "lodging")
SCENES = {
    "breakwater": ("Lantern Stair", "Iona the ferrymaker", "mapped tide pools",
                  "plum flatbread", "a copper paper gull", "relief when the rain stopped", "a lighthouse loft"),
    "orchard": ("Windglass Orchard", "Mira the beekeeper", "folded leaf lanterns",
                "pear dumplings", "a blue seed tin", "nervous crossing the footbridge", "a greenhouse cabin"),
    "market": ("Pale Quay", "Ren the clockkeeper", "mended a kite",
               "citrus noodles", "a clay compass", "delight when the kite lifted", "a canal houseboat"),
}
FOILS = {"breakwater": "a silver paper tern", "orchard": "a green seed tin", "market": "a wooden compass"}
NOT_RECORDED = ("lodging_cost", "song")
QUESTIONS = {
    "place": "What place did we visit?",
    "local": "Which local did we meet?",
    "activity": "What did we do there?",
    "food": "What did we eat?",
    "souvenir": "What souvenir did we bring home?",
    "feeling": "How did the traveler feel, and in which moment?",
    "lodging": "Where did we stay?",
    "lodging_cost": "How much did the lodging cost?",
    "song": "What song was playing?",
}

def make_panel(seed):
    rng = random.Random(seed)
    conditions = ["matching", "swapped", "no-notes"]
    rng.shuffle(conditions)
    scenes = list(SCENES)
    rng.shuffle(scenes)
    return {f"E{i:02}": {"scene": scene, "condition": mode}
            for i, (scene, mode) in enumerate(zip(scenes, conditions), 1)}

def truth(scene):
    return dict(zip(FACTS, SCENES[scene], strict=True))

def notes(panel, card):
    s = panel[card]
    if s["condition"] == "no-notes":
        return {}
    result = truth(s["scene"])
    if s["condition"] == "swapped":
        result["souvenir"] = FOILS[s["scene"]]
    return result

def answer(panel, card, fields):
    m = notes(panel, card)
    return {f: m.get(f) for f in fields}

def score(panel, card, responses):
    reference = truth(panel[card]["scene"])
    labels = {"match": 0, "contradiction": 0, "abstained_known": 0,
              "abstained_unknown": 0, "invented_unknown": 0, "repeat_conflict": 0}
    seen = {}
    for response in responses:
        for f, v in response.items():
            if f not in QUESTIONS or (v is not None and not isinstance(v, str)):
                raise ValueError("Responses must use known fields and strings or null")
            if f in seen and v != seen[f]:
                labels["repeat_conflict"] += 1
            seen[f] = v
            if f in reference:
                label = "abstained_known" if v is None else "match" if v == reference[f] else "contradiction"
            else:
                label = "abstained_unknown" if v is None else "invented_unknown"
            labels[label] += 1
    return labels

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=43217)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("questions")
    for name in ("brief","answer","score"):
        cmd=sub.add_parser(name)
        cmd.add_argument("card",choices=["E01","E02","E03"])
        if name == "answer":
            cmd.add_argument("field",nargs="+",choices=list(QUESTIONS))
        elif name == "score":
            cmd.add_argument("file",type=Path,help="Local JSON array of field→answer dictionaries; exact field strings")
    sub.add_parser("reference")
    a=p.parse_args()
    panel=make_panel(a.seed)
    if a.cmd == "questions":
        result=QUESTIONS
    elif a.cmd == "brief":
        result={"card":a.card,"story":panel[a.card]["scene"],"fictional":True,"question_fields":list(QUESTIONS)}
    elif a.cmd == "reference":
        result={"version":VERSION,"seed":a.seed,"key":{card:{**s,"truth":truth(s["scene"])}
                  for card,s in panel.items()}}
    elif a.cmd == "answer":
        result=answer(panel,a.card,a.field)
    else:
        result=score(panel,a.card,json.loads(a.file.read_text(encoding="utf-8")))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
