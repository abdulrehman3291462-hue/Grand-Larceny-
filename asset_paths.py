"""Single source of truth for asset file paths (names match fetch_assets.py)."""
import os

PBR_SETS = ["asphalt", "sand", "brick"]
MAPS = ["albedo", "normal", "roughness"]
MODEL_NAMES = ["sedan-sports","race","sedan","truck","suv","van","taxi","police","bench"]

def texture(name, kind="albedo"): return f"assets/textures/{name}_{kind}.jpg"
def model(name): return f"assets/models/{name}.glb"

def report(log_dir=None):
    wanted = [texture(n,k) for n in PBR_SETS for k in MAPS] + [model(n) for n in MODEL_NAMES]
    wanted += ["assets/splash.jpg"] + [f"assets/loading/slide{i}.jpg" for i in (1,2,3)]
    missing = [p for p in wanted if not os.path.isfile(p)]
    lines = [f"MISSING ASSET: {p}" for p in missing] or ["All assets present."]
    print("\n".join(lines))
    if log_dir:      # the windowed .exe has no console
        try:
            os.makedirs(log_dir, exist_ok=True)
            with open(os.path.join(log_dir,"asset_check.log"),"w") as f: f.write("\n".join(lines))
        except OSError: pass
