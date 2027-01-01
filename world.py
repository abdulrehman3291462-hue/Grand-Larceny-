import random
from ursina import Entity, Text, color, Vec3
from textures import tex
import shapes

def neon(pos,scale,col):
    """Self-lit strip, unaffected by the sun."""
    Entity(model="cube", position=pos, scale=scale, color=col).setShaderOff(20)
boxes = []   # (x, z, half_x, half_z, height)

def rgb(r,g,b,a=255): return color.rgb32(r,g,b,a)

def block(x,z,w,h,d,texture=None,col=color.white,solid=True):
    e = Entity(model="cube", position=(x,h/2,z), scale=(w,h,d), color=col,
               texture=tex(texture) if texture else None)
    if solid: boxes.append((x,z,w/2,d/2,h))
    return e

roofs = []

def water(x,z): return abs(x)<200 and z<-81 and not (abs(x)<4 and z>-83)

def ground(x,z,y):
    """Highest surface under a point."""
    tops = [h for bx,bz,hx,hz,h in boxes if abs(x-bx)<hx and abs(z-bz)<hz and y>=h-.3]
    tops += [h for bx,bz,hx,hz,h,_ in roofs if abs(x-bx)<hx and abs(z-bz)<hz and y>=h-.3]
    return max(tops, default=0)

def room(x,z,w,d,h,col,texture="stucco"):
    """Walk-in building with a front door facing south."""
    block(x,z+d/2,w,h,.4,texture,col)
    for s in (-1,1):
        block(x+s*w/2,z,.4,h,d,texture,col)
        block(x+s*(w/4+1),z-d/2,w/2-2,h,.4,texture,col)
    Entity(model="plane", position=(x,.03,z), scale=(w,1,d), color=rgb(120,90,70))
    roof = Entity(model="cube", position=(x,h,z), scale=(w,.2,d), color=col)
    if h>4: Entity(model="cube", position=(x,(h+3.5)/2,z-d/2), scale=(4,h-3.5,.4), color=col).world_parent = roof
    roofs.append((x,z,w/2,d/2,h,roof))

def furnish(x,z,kind):
    """0 apartment, 1 office, 2 bar, 3 gym"""
    wood, dark = rgb(130,85,55), rgb(35,35,45)
    if kind==0:
        block(x-3,z+4,2.6,.7,3.6,col=rgb(70,100,200)); block(x+3,z+1,1.4,1,3.5,"fabric",rgb(200,70,90))
        block(x+1,z+5.3,3,2,.3,col=dark)
    elif kind==1:
        for dz in (-1,3):
            for dx in (-2.8,2.8):
                block(x+dx,z+dz,2,1,1.2,col=wood); block(x+dx,z+dz+.3,.8,1.6,.2,col=dark)
    elif kind==2:
        block(x,z+3,6,1.2,.9,col=wood); block(x,z+5.4,7,2.8,.6,"brick")
        for dx in (-2,0,2): block(x+dx,z+1.8,.6,.8,.6,col=rgb(230,60,60))
    else:
        for dx in (-3,0,3):
            block(x+dx,z+3,.9,.5,2.4,col=dark); block(x+dx,z+4,2,1.2,.2,col=rgb(180,185,195))

def local(x): return x-400*round(x/400)

def blocked(x,z,y=0,r=.4):
    if abs(local(x))>78 or z>78 or z<(-150 if abs(x)<200 else -78): return True
    return any(abs(x-bx)<hx+r and abs(z-bz)<hz+r and y<h-.1 for bx,bz,hx,hz,h in boxes)

def sign(x,y,z,label,col):
    holder = Entity(position=(x,y,z), billboard=True)
    holder.setShaderOff(20)
    Text(parent=holder, text=label, origin=(0,0), scale=28, color=col)

SHOPS = {"Southbound Cuts":(-12,8), "Drip & Threads":(12,8), "24/7 Market":(0,-22), "Iron Palm Armory":(-12,-22)}
SAFEHOUSES = {"Chris":(-30,-46), "Elena":(30,18)}

def build():
    rng = random.Random(7)
    Entity(model="plane", scale=170, texture=tex("asphalt"), texture_scale=(30,30))
    Entity(model="plane", scale=(170,1,25), position=(0,.02,-68), texture=tex("sand"), texture_scale=(20,3))
    Entity(model="plane", scale=(170,1,60), position=(0,0,-112), color=rgb(30,150,190)).set_shader_input("water",1.0)
    for x in range(-72,73,12):      # boardwalk palms
        block(x,-58,.6,5,.6).visible = False
        shapes.palm(x,-58)
    pinks = [rgb(255,150,190), rgb(120,225,230), rgb(255,200,120), rgb(190,150,255)]
    for x in (-62,-45,45,62):
        for z in (-25,0,25,50):
            room(x,z,10,12,rng.randint(7,18),rng.choice(pinks))
            furnish(x,z,len(roofs)%4)
            tall, glow = roofs[-1][4], rng.choice((rgb(255,60,190),rgb(60,235,255)))
            for y in range(4,int(tall)+1,3): neon((x,y,z-6.3),(10.4,.14,.14),glow)
            for s in (-1,1): neon((x+s*2.2,2,z-6.3),(.16,4,.16),glow)
    for x,z,n in ((-20,45,"NEON STRIP"),(20,50,"OCEANFRONT PENTHOUSE"),(0,35,"SOUTHBOUND VAULT")):
        room(x,z,12,8,9,rgb(235,170,230),"brick" if n=="SOUTHBOUND VAULT" else "stucco")
        block(x,z+2.8,4,1.1,1,col=rgb(90,40,110))
        for s in (-4,4): block(x+s,z,1.6,1,1.6,col=rgb(255,60,170))
        if n=="SOUTHBOUND VAULT": block(x+4,z+3,2.5,3,1,col=rgb(170,175,185))
        sign(x,12.5,z-4,n,rgb(255,60,170))
        for y in (4.4,6.6,9): neon((x,y,z-4.3),(12.4,.16,.16),rgb(60,235,255))
        for s in (-.7,0,.7): neon((x+s,7.5,z-4.35),(.25,7,.2),rgb(255,60,190))
    for i in range(10):             # South Port docks
        block(48+(i%5)*6, 66+(i//5)*7, 5, 3, 3, "fabric", rng.choice([rgb(200,60,50),rgb(50,100,190),rgb(220,170,40)]))
    sign(60,6,64,"SOUTH PORT DOCKS",color.orange)
    block(0,-76,8,.2,14,col=rgb(120,85,55),solid=False)
    for name,(x,z) in SHOPS.items():
        room(x,z+4,8,6,5,color.white,"brick"); block(x,z+5.5,4,1.1,.8,col=rgb(130,80,50)); sign(x,6,z+1,name+"  [E]",color.yellow)
    for name,(x,z) in SAFEHOUSES.items():   # open-fronted, walk in
        for dx,dz,w,d in ((0,-4,10,.5),(-5,0,.5,8),(5,0,.5,8)):
            block(x+dx,z+dz,w,4,d,"stucco",rgb(170,220,255))
        block(x-2,z-2.5,3,.8,1.5,"fabric",rgb(150,50,90))
        sign(x,5,z,name+"'s Safehouse",color.cyan)
    for x,z in ((-20,-10),(20,-10),(0,20),(-35,30),(35,-35),(10,-45)):   # vaultable barriers
        block(x,z,5,1.1,.5,col=rgb(230,230,235))
