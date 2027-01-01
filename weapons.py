import math
from ursina import Entity, Vec3, color, time, destroy, held_keys
from world import rgb
from vehicles import boom

#  name: price, ammo per buy, range, cooldown, aim cone, damage, automatic
GUNS = {"Fists":(0,0,3,.4,.3,1,False), "Slugger Bat":(100,0,3.8,.5,.3,2,False),
        "Viper Pistol":(400,48,35,.3,.96,2,False), "Hornet SMG":(1200,120,30,.09,.95,1,True),
        "Breaker Shotgun":(1500,24,16,.8,.85,6,False), "Longreach Rifle":(3000,90,60,.14,.98,3,True),
        "Thunder RPG":(8000,6,55,1.4,.92,20,False), "Pineapple Grenade":(600,5,18,1.0,.8,15,False)}

class Arsenal:
    def __init__(self, game):
        self.g, self.now, self.wait, self.heat, self.model = game, "Fists", 0, 0, None

    def ammo(self): return self.g.data["guns"].get(self.now,0)

    def select(self, i):
        name = list(GUNS)[i]
        if name=="Fists" or name in self.g.data["guns"]: self.now = name; self.show()
        else: self.g.hud.say("Buy it at Iron Palm Armory")

    def show(self):
        if self.model: destroy(self.model); self.model = None
        if self.now!="Fists":
            size = (.1,.12,1.1) if GUNS[self.now][2]>30 else (.1,.14,.5)
            self.model = Entity(parent=self.g.ctl.hero.arms[1], model="cube", position=(0,-.8,.15),
                                scale=size, rotation_x=90, color=rgb(30,30,35))

    def fire(self):
        g = self.g
        _, pack, rng, cool, cone, dmg, _ = GUNS[self.now]
        if self.wait>0 or (pack and self.ammo()<=0): return
        self.wait = cool
        h, f = g.ctl.hero, g.ctl.forward()
        if pack:
            g.data["guns"][self.now] -= 1
            if self.heat<=0: g.cops.crime(); self.heat = 6
        if not g.ride: h.rotation_y = g.ctl.yaw
        targets = []
        for t in g.foes+g.cops.units:
            v = Vec3(t.x-h.x,0,t.z-h.z)
            if v.length()<rng and v.normalized().dot(f)>cone: targets.append((v.length(),t))
        targets.sort(key=lambda p:p[0])
        if self.now in ("Thunder RPG","Pineapple Grenade"):
            point = targets[0][1].position if targets else h.position+f*rng
            boom(point)
            for t in g.foes+g.cops.units:
                if (t.position-point).length()<7: self.hit(t,dmg)
            return
        if targets:
            for _,t in targets[:3 if self.now=="Breaker Shotgun" else 1]: self.hit(t,dmg)
        if pack:
            end = targets[0][0] if targets else rng
            tr = Entity(model="cube", position=h.position+Vec3(0,1.4,0)+f*(end/2), rotation_y=g.ctl.yaw,
                        scale=(.04,.04,end), color=rgb(255,240,120))
            destroy(tr, delay=.05)

    def hit(self, t, dmg):
        g = self.g
        police = t in g.cops.units
        t.hp = getattr(t,"hp",8 if police else 2)-dmg
        if t.hp>0: return
        (g.cops.units if police else g.foes).remove(t)
        boom(t.position); destroy(t)
        g.data["cash"] += 100 if police else 50

    def update(self):
        self.wait -= time.dt; self.heat -= time.dt
        if held_keys["left mouse"] and GUNS[self.now][6]: self.fire()
        if self.wait>0 and self.model and not self.g.ride: self.g.ctl.hero.arms[1].rotation_x = -90
