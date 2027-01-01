import os, json
DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "GrandLarcenySouthbound")
PATH = os.path.join(DIR, "gls_save.json")

def default():
    return {"active":"Chris", "cash":500, "mission":1, "medkits":1, "drinks":1, "gear":False,
            "pos":{"Chris":[-30,-42], "Elena":[30,22]},
            "look":{"Chris":{"hair":"Brown Crop","outfit":"Floral","watch":"Gold"},
                    "Elena":{"hair":"Black Bob","outfit":"Neon","watch":"Silver"}},
            "owned":["Brown Crop","Black Bob","Floral","Neon","Gold","Silver"], "contracts":0, "guns":{}, "garage":[], "houses":[], "home":"Chris Safehouse", "cans":0, "picks":False}

def load():
    data = default()
    try:
        with open(PATH) as f: data.update(json.load(f))
    except (OSError, ValueError): pass
    return data

def save(data):
    os.makedirs(DIR, exist_ok=True)
    with open(PATH+".tmp", "w") as f: json.dump(data, f)
    os.replace(PATH+".tmp", PATH)
