import os, random
from PIL import Image, ImageDraw
from ursina import Texture
from save_system import DIR
import asset_paths
from panda3d.core import SamplerState

def _sharp(path):
    """Loads with mipmaps so large maps do not shimmer."""
    t = Texture(Image.open(path).convert("RGBA"))
    t._texture.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    t._texture.setAnisotropicDegree(4)
    return t
CACHE = os.path.join(DIR, "cache_textures")
BASE = {"asphalt":(55,55,62), "sand":(225,200,145), "stucco":(240,235,240), "leaves":(40,150,75),
        "brick":(165,80,60), "fabric":(235,235,235), "hair":(235,235,235), "skin":(235,230,225), "watch":(235,235,235)}
_cache = {}

def tex(name):
    if name in _cache: return _cache[name]
    folder = "assets/textures/"
    for override in (asset_paths.texture(name), folder+name+".png", folder+name+".jpg"):
        if os.path.isfile(override):
            try:
                _cache[name] = _sharp(override)
                return _cache[name]
            except Exception as error: print("bad texture", override, error)
    path = os.path.join(CACHE, name+".png")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        rng = random.Random(name)
        im = Image.new("RGB", (512,512), BASE[name]); d = ImageDraw.Draw(im)
        for _ in range(5000):
            x,y,v = rng.randrange(512), rng.randrange(512), rng.randint(-18,18)
            d.rectangle((x,y,x+4,y+(24 if name=="hair" else 4)), fill=tuple(max(0,min(255,c+v)) for c in BASE[name]))
        if name == "brick":
            for row,y in enumerate(range(0,512,40)):
                d.line((0,y,512,y), fill=(200,190,180), width=4)
                for x in range((row%2)*40,512,80): d.line((x,y,x,y+40), fill=(200,190,180), width=4)
        if name == "stucco":
            for y in range(50,480,110):
                for x in range(40,480,110): d.rectangle((x,y,x+55,y+65), fill=(70,110,150))
        im.save(path)
    _cache[name] = Texture(Image.open(path).convert("RGBA"))
    return _cache[name]

def pbr_maps():
    """{albedo texture id: (normal, roughness)} for sets that are complete."""
    found = {}
    for name in asset_paths.PBR_SETS:
        paths = [asset_paths.texture(name,k) for k in ("normal","roughness")]
        if name in _cache and all(map(os.path.isfile,paths)):
            try: found[id(_cache[name])] = tuple(_sharp(p) for p in paths)
            except Exception as error: print("bad PBR map", name, error)
    return found
