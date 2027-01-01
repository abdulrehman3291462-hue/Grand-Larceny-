"""Shaped low-poly meshes, plus optional .glb model packs from assets/models."""
import os, math, builtins
from functools import lru_cache
import asset_paths
from panda3d.core import Filename, MaterialAttrib, ColorAttrib
from ursina import Entity, Mesh, color

TURN = 0      # set to 180 if imported models drive backwards

def stitch(rings):
    """Joins equal-sized rings of points into a closed, flat-shaded solid."""
    verts, uvs = [], []
    def tri(a,b,c):
        verts.extend((a,b,c)); uvs.extend(((0,0),(1,0),(1,1)))
    n = len(rings[0])
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            j = (i+1)%n
            tri(a[i],a[j],b[j]); tri(a[i],b[j],b[i])
    for ring in (rings[0],rings[-1]):
        for i in range(1,n-1): tri(ring[0],ring[i],ring[i+1])
    return Mesh(vertices=verts, triangles=list(range(len(verts))), uvs=uvs, static=True)

def car_section(z,w,y0,y1,top):
    mid = y0+(y1-y0)*.65
    return [(-w*.85,y0,z),(-w,mid,z),(-top,y1,z),(top,y1,z),(w,mid,z),(w*.85,y0,z)]

#  lower body: (z, half width, roof line), z and width as fractions
BODY = {"wedge":[(-.5,.9,1),(-.3,1,1.05),(.05,.97,.92),(.3,1,.75),(.5,.82,.45)],
        "boxy":[(-.5,.92,1),(-.3,1,1.05),(.1,.98,1),(.35,1,.92),(.5,.88,.7)]}

@lru_cache(maxsize=None)
def body_mesh(shape,w,h,length,base):
    return stitch([car_section(z*length, w*.5*s, base, base+h*t, w*.4*s) for z,s,t in BODY[shape]])

@lru_cache(maxsize=None)
def cabin_mesh(w,h,length,z,base):
    half = length/2
    return stitch([car_section(z+dz, w*.5, base, base+y, w*t) for dz,y,t in
                   ((-half-.3,.06,.45),(-half*.6,h,.34),(half*.35,h,.34),(half+.55,.06,.45))])

@lru_cache(maxsize=None)
def taper():
    """Rounded eight-sided limb, 1 unit each way, wider at the top."""
    def ring(y,s):
        return [(math.cos(a*math.pi/4+.39)*.54*s, y, math.sin(a*math.pi/4+.39)*.54*s) for a in range(8)]
    return stitch([ring(-.5,.7),ring(-.3,.82),ring(.3,1.08),ring(.5,.86)])

@lru_cache(maxsize=None)
def trunk_mesh():
    return stitch([[(math.cos(a*1.047)*(.34-i*.035)+(i/5)**2*.9, i, math.sin(a*1.047)*(.34-i*.035)) for a in range(6)] for i in range(6)])

@lru_cache(maxsize=None)
def frond_mesh():
    pts = [(0,0,.15),(1,.55,.55),(2,.6,.6),(3,.15,.4),(3.8,-.8,.04)]
    return stitch([[(-w,y,z),(0,y+.14,z),(w,y,z),(0,y-.04,z)] for z,y,w in pts])

def palm(x,z):
    Entity(model=trunk_mesh(), position=(x,0,z), color=color.rgb32(150,105,65), double_sided=True)
    for i in range(8):
        Entity(model=frond_mesh(), position=(x+.9,5,z), rotation_y=i*45, color=color.rgb32(40,150+(i%2)*30,70), double_sided=True)

def _load(parent, name, length):
    """Uses assets/models/<name>.glb when present. Returns True if it did."""
    path = os.path.abspath(asset_paths.model(name))
    if not os.path.exists(path): return False
    try: model = builtins.base.loader.loadModel(Filename.from_os_specific(path))
    except OSError: return False
    for node in model.findAllMatches("**/+GeomNode"):      # keep material colours in our shader
        gn = node.node()
        for i in range(gn.getNumGeoms()):
            state = gn.getGeomState(i); attr = state.getAttrib(MaterialAttrib)
            if attr and attr.getMaterial() and attr.getMaterial().hasBaseColor():
                gn.setGeomState(i, state.setAttrib(ColorAttrib.makeFlat(attr.getMaterial().getBaseColor())))
    holder = Entity(parent=parent, rotation_y=TURN)
    model.reparentTo(holder)
    low, high = model.getTightBounds()
    size = max(high.x-low.x, high.z-low.z) or 1
    model.setScale(length/size)
    low, high = model.getTightBounds()
    model.setPos(-(low.x+high.x)/2, -low.y, -(low.z+high.z)/2)
    return True

def load(parent, name, length):
    """A broken or unreadable model falls back to the built-in mesh."""
    try: return _load(parent, name, length)
    except Exception as error:
        print("bad model", name, error)
        return False
