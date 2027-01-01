import random
from ursina import Entity, Vec3, Text, Func, color, time, destroy
import world
from world import rgb
from vehicles import boom

CLINIC = (-62,-40)

class Body:
    """Injuries, wetness, interiors and gravity for anything left in the air."""
    def __init__(self, game):
        self.g, self.drip = game, 0
        self.label = Text(position=(-.86,.14), color=color.orange)
        x,z = CLINIC
        world.room(x,z,10,8,4,rgb(240,250,255))
        world.sign(x,5.5,z-4,"SOUTHBOUND CLINIC  [E]",color.red)
        world.block(x-2.5,z+1,2,.8,3.5,col=color.white)
        Entity(model="cube", position=(x+2,1,z+2), scale=(.6,1.6,.4), color=color.white)   # doctor
        Entity(model="sphere", position=(x+2,2.05,z+2), scale=.45, color=rgb(210,160,125))

    def interact(self):
        g = self.g; h = g.ctl.hero
        if abs(h.x-CLINIC[0])>5 or abs(h.z-CLINIC[1])>4: return False
        g.menu.show("DOCTOR", [("Treatment $300 (free if broke)",Func(self.treat)),("Close",g.menu.close)])
        return True

    def treat(self):
        g = self.g
        g.data["cash"] = max(0,g.data["cash"]-300)
        g.health, g.ctl.hero.broken = 100, False
        g.menu.close(); g.save(); g.hud.say("Doctor: all patched up")

    def update(self):
        g, dt = self.g, min(time.dt,.05)
        h = g.ctl.hero
        if g.ride: g.ctl.swimming = False
        if h.impact:
            v, h.impact = h.impact, 0
            if v>11: g.health -= (v-11)*5; g.hud.say("Hard fall!")
            if v>16: h.broken = True; g.hud.say("CRACK! Broken leg. Find the Clinic")
        if g.ctl.swimming and not g.ride:
            h.wet = 30
            if g.ctl.stamina<=0: g.health -= 8*dt
        elif h.wet>0:
            h.wet -= dt; self.drip -= dt
            if self.drip<=0:
                self.drip = .15
                d = Entity(model="sphere", scale=.07, color=rgb(120,200,255),
                           position=h.position+Vec3(random.uniform(-.3,.3),1.3,random.uniform(-.3,.3)))
                d.animate_y(h.y,.5); destroy(d,delay=.5)
        soaked = h.wet>0
        if soaked != getattr(h,"soaked",False):
            h.soaked = soaked; h.apply_look()
            if soaked:
                for e in [h.torso,h.hips]+h.sleeves+h.shins: e.color = e.color.tint(-.25)
        for x,z,hx,hz,ht,roof in world.roofs:
            roof.enabled = not (abs(h.x-x)<hx and abs(h.z-z)<hz and h.y<ht-.5)
        for c in g.chars.values():
            if c is not h and c.y>0: c.y = max(world.ground(c.x,c.z,c.y),c.y-12*dt)
        for v in g.cars:
            if v.kind=="heli": v.rotor.rotation_y += (1100 if v is g.ride else 0)*dt
            if v is g.ride or v.kind=="boat": continue
            floor = world.ground(v.x,v.z,v.y+.5)
            if v.y>floor:
                v.fall += 20*dt; v.y = max(floor,v.y-v.fall*dt)
                if v.y==floor and v.fall>12: boom(v.position)
            else: v.fall = 0
        self.label.text = ("BROKEN LEG - see the doctor  " if h.broken else "")+("SWIMMING" if g.ctl.swimming else "WET" if soaked else "")
