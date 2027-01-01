import math, random
from ursina import Entity, Vec3, Text, color, time, destroy
import world
from world import rgb
from vehicles import Vehicle, box, boom

class Police:
    def __init__(self):
        self.stars, self.units, self.lost, self.spawn_wait = 0, [], 0, 0
        self.label = Text(position=(.52,.47), scale=1.3, color=color.yellow)

    def raise_to(self, n):
        self.stars = min(5,max(self.stars,n)); self.lost = 0

    def crime(self): self.raise_to(self.stars+1)

    def clear(self):
        for u in self.units: destroy(u)
        self.units, self.stars = [], 0

    def spawn(self, p, kind):
        a = random.uniform(0,6.28)
        lx = world.local(p.x)
        x,z = p.x-lx+max(-74,min(74,lx+math.sin(a)*40)), max(-55,min(74,p.z+math.cos(a)*40))
        if kind=="heli":
            u = Entity(position=(x,16,z)); u.kind = "heli"
            box(u,(0,0,0),(1.6,1.4,3),rgb(20,30,60)); box(u,(0,0,-2.6),(.3,.3,3),rgb(20,30,60))
            u.rotor = box(u,(0,1,0),(7,.08,.3),color.black)
        else:
            u = Vehicle(kind,x,z,rgb(20,20,30) if kind=="car" else rgb(50,60,80),police=True)
        self.units.append(u)

    def update(self, p):
        """Moves the police and returns damage per second to the player."""
        dt = min(time.dt,.05)
        self.label.text = "WANTED " + "* "*self.stars + "- "*(5-self.stars) if self.stars else ""
        if not self.stars: return 0
        kinds = ["car"]*min(self.stars,4) + (["heli"] if self.stars>=4 else []) + (["tank"] if self.stars==5 else [])
        self.spawn_wait -= dt
        if self.spawn_wait<=0:
            have = [u.kind for u in self.units]
            for k in kinds:
                if have.count(k)<kinds.count(k): self.spawn(p,k); self.spawn_wait = 2.5; break
        hurt, nearest = 0, 999
        for i,u in enumerate(self.units):
            v = Vec3(p.x-u.x,0,p.z-u.z); d = v.length(); nearest = min(nearest,d)
            u.rotation_y = math.degrees(math.atan2(v.x,v.z))
            if u.kind=="heli":
                u.rotor.rotation_y += 900*dt
                if d>8: u.position += v.normalized()*14*dt
                elif p.y<20: hurt += 3
                continue
            stop = 14 if u.kind=="tank" else 3+i*.6
            if d>stop:
                step = v.normalized()*(7 if u.kind=="tank" else 13+self.stars)*dt
                for s in (Vec3(step.x,0,0),Vec3(0,0,step.z)):
                    n = u.position+s
                    if not world.blocked(n.x,n.z,0,.8) and n.z>-80: u.position = n
            if d<stop+2 and p.y<4: hurt += 7 if u.kind=="tank" else 3
        self.lost = self.lost+dt if nearest>32 else 0
        if self.lost>10: self.stars -= 1; self.lost = 0
        if not self.stars: self.clear()
        return hurt

    def shell(self, pos, forward):
        for u in self.units[:]:
            v = u.position-pos
            if v.length()<30 and v.normalized().dot(forward)>.93:
                boom(u.position); self.units.remove(u); destroy(u)
                return True
        boom(pos+forward*18)
        return False
