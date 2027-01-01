"""CC0 asset downloader. Usage: python fetch_assets.py [--force] [--strict] [--max-size=4096]
Textures: ambientCG, with Poly Haven as backup. Models: Kenney Car Kit and Poly Haven."""
import io, os, re, sys, json, struct, zipfile, posixpath, urllib.request
from urllib.parse import unquote
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
AGENT = "GrandLarcenySouthbound/1.0 (asset build script)"
POLY = "https://api.polyhaven.com"

# ---- MANIFEST -----------------------------------------------------------------
#  name: (ambientCG id, resolution, Poly Haven search word). 4K = hero surfaces.
TEXTURES = {"asphalt": ("Asphalt012","4K","asphalt"), "sand": ("Ground054","4K","sand"),
            "brick": ("Bricks059","2K","brick")}
CARS = ["sedan-sports","race","sedan","truck","suv","van","taxi","police"]
KENNEY = [("https://kenney.nl/assets/car-kit", r"""https://[^"']*kenney_car-kit[^"']*\.zip"""),
          "https://opengameart.org/sites/default/files/kenney_car-kit_3.1.zip"]
POLY_MODELS = {"bench": "bench"}           # saved name: search word
# -------------------------------------------------------------------------------

def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if not data: raise ValueError("empty download: " + url)
    return data

def warn(message): print("::warning::" + message)

def have(path): return os.path.isfile(path) and os.path.getsize(path) > 0

def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part","wb") as f: f.write(data)
    os.replace(path + ".part", path)
    print(f"saved {os.path.relpath(path, ROOT)} ({len(data)//1024} KB)")

def jpg(data, limit):
    image = Image.open(io.BytesIO(data)).convert("RGB")
    image.thumbnail((limit,limit), Image.LANCZOS)
    out = io.BytesIO(); image.save(out,"JPEG",quality=88, optimize=True)
    return out.getvalue()

def poly_find(kind, word):
    assets = json.loads(get(f"{POLY}/assets?t={kind}"))
    hits = [i for i in assets if word in i.lower()]
    if not hits: raise ValueError(f"Poly Haven has no {kind} matching {word}")
    return max(hits, key=lambda i: assets[i].get("download_count",0))

def from_ambientcg(asset, res):
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={asset}_{res}-JPG.zip")))
    pick = lambda end: z.read(next(n for n in z.namelist() if n.endswith(end)))
    return {"albedo": pick("_Color.jpg"), "normal": pick("_NormalGL.jpg"), "roughness": pick("_Roughness.jpg")}

def from_polyhaven(word, res):
    files = json.loads(get(f"{POLY}/files/{poly_find('textures', word)}"))
    keys = {"albedo":"Diffuse", "normal":"nor_gl", "roughness":"Rough"}
    return {k: get(files[v][res.lower()]["jpg"]["url"]) for k,v in keys.items()}

def pack_glb(gltf, read, chunk=b""):
    """Embeds every external buffer and image, giving one self-contained .glb."""
    blob = bytearray()
    def add(data):
        blob.extend(b"\0" * (-len(blob) % 4))
        start = len(blob); blob.extend(data)
        return start
    starts = [add(read(b["uri"]) if "uri" in b else chunk[:b["byteLength"]]) for b in gltf.get("buffers",[])]
    views = gltf.setdefault("bufferViews",[])
    for view in views:
        view["byteOffset"] = view.get("byteOffset",0) + starts[view["buffer"]]
        view["buffer"] = 0
    for image in gltf.get("images",[]):
        if "uri" not in image: continue
        data = read(image.pop("uri"))
        views.append({"buffer":0, "byteOffset":add(data), "byteLength":len(data)})
        image["bufferView"] = len(views)-1
        image["mimeType"] = "image/png" if data[:4]==b"\x89PNG" else "image/jpeg"
    blob.extend(b"\0" * (-len(blob) % 4))
    gltf["buffers"] = [{"byteLength":len(blob)}]
    text = json.dumps(gltf).encode(); text += b" " * (-len(text) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28+len(text)+len(blob)) + struct.pack("<I4s",len(text),b"JSON") + text
            + struct.pack("<I4s",len(blob),b"BIN\0") + bytes(blob))

def read_glb(data):
    size = struct.unpack_from("<I",data,12)[0]
    return json.loads(data[20:20+size]), data[28+size:]

def kenney_zip():
    errors = []
    for url in KENNEY:
        try:
            if isinstance(url, tuple):
                page, pattern = url
                url = re.search(pattern, get(page).decode("utf-8","ignore")).group(0)
            return zipfile.ZipFile(io.BytesIO(get(url)))
        except Exception as error: errors.append(str(error))
    raise RuntimeError("; ".join(errors))

def fetch(force=False, max_size=4096):
    failed = []
    folder = lambda *p: os.path.join(ROOT,"assets",*p)
    for name,(asset,res,word) in TEXTURES.items():
        paths = {k: folder("textures",f"{name}_{k}.jpg") for k in ("albedo","normal","roughness")}
        if not force and all(map(have, paths.values())): continue
        limit = min(max_size, 4096 if res=="4K" else 2048)
        try:
            try: maps = from_ambientcg(asset,res)
            except Exception as error:
                warn(f"ambientCG {asset}: {error}; trying Poly Haven")
                maps = from_polyhaven(word,res)
            ready = {k: jpg(maps[k],limit) for k in paths}
            for k,path in paths.items(): save(path, ready[k])
        except Exception as error:
            warn(f"texture {name}: {error}"); failed.append(name)

    cars = [n for n in CARS if force or not have(folder("models",n+".glb"))]
    if cars:
        try:
            z = kenney_zip()
            for name in cars:
                try:
                    member = next(n for n in z.namelist() if ("/"+n).endswith(f"/{name}.glb"))
                    gltf, chunk = read_glb(z.read(member))
                    read = lambda uri: z.read(posixpath.normpath(posixpath.join(posixpath.dirname(member), unquote(uri))))
                    save(folder("models",name+".glb"), pack_glb(gltf, read, chunk))
                except Exception as error:
                    warn(f"model {name}: {error!r}"); failed.append(name)
        except Exception as error:
            warn(f"Kenney Car Kit: {error}"); failed += cars

    for name,word in POLY_MODELS.items():
        path = folder("models",name+".glb")
        if not force and have(path): continue
        try:
            entry = json.loads(get(f"{POLY}/files/{poly_find('models', word)}"))["gltf"]["1k"]["gltf"]
            parts = entry.get("include",{})
            read = lambda uri: get(parts[unquote(uri)]["url"])
            save(path, pack_glb(json.loads(get(entry["url"])), read))
        except Exception as error:
            warn(f"model {name}: {error!r}"); failed.append(name)
    return failed

if __name__ == "__main__":
    size = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--max-size=")), 4096)
    failed = fetch("--force" in sys.argv, size)
    total = sum(os.path.getsize(os.path.join(d,f)) for d,_,files in os.walk(os.path.join(ROOT,"assets")) for f in files)
    print(f"assets total {total/1e6:.0f} MB; failed: {failed or 'none'}")
    sys.exit(1 if failed and "--strict" in sys.argv else 0)
