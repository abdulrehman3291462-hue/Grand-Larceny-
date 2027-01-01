import math, random
from ursina import Entity, Vec3, color, time, distance_xz
import world
from world import rgb

class City:
    """Walking locals and cash pickups."""
    def __init__(self):
        self.people, self.cash = [], []
        for i in range(16):
            p = Entity(position=self.free())
            Entity(parent=p, model="cube", y=.95, scale=(.45,1,.3), color=color.random_color())
            Entity(parent=p, model="sphere", y=1.65, scale=.38, color=rgb(200,150,115))
            p.rotation_y = random.uniform(0,360)
            self.people.append(p)
        for i in range(12):
            self.cash.append(Entity(model="cube", position=self.free()+Vec3(0,.6,0), scale=(.6,.35,.1), color=rgb(60,220,90)))

    def free(self):
        while True:
            x,z = random.uniform(-70,70), random.uniform(-55,70)
            if not world.blocked(x,z,0,1): return Vec3(x,0,z)

    def eject(self, v):
        p = self.people[0]; self.people.append(self.people.pop(0))
        p.position = (v.x+2.5,0,v.z)

    def update(self, g):
        h, dt = g.ctl.hero, time.dt
        scared = g.arsenal.heat>0 or (g.ride and abs(g.ride.speed)>8)
        for p in self.people:
            speed = 1.5
            if scared and distance_xz(p.position,h.position)<14:
                p.rotation_y = math.degrees(math.atan2(p.x-h.x,p.z-h.z)); speed = 7
            r = math.radians(p.rotation_y)
            n = p.position+Vec3(math.sin(r),0,math.cos(r))*speed*dt
            if world.blocked(n.x,n.z) or n.z<-80: p.rotation_y += random.uniform(90,270)
            else: p.position = n
        for c in self.cash:
            c.rotation_y += 120*dt
            if distance_xz(c.position,h.position)<2:
                amount = random.randint(2,8)*25
                g.data["cash"] += amount; g.hud.say(f"Picked up ${amount}")
                c.position = self.free()+Vec3(0,.6,0)
