import math, random
from panda3d.core import Shader, Vec2, Vec3 as PVec3
from PIL import Image, ImageDraw
from ursina import Entity, Text, Texture, Vec3, Func, camera, color, scene, window, time
import world, shapes
from world import rgb
from textures import pbr_maps
from vehicles import Vehicle

VERT = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix, p3d_ModelMatrix;
uniform vec2 texture_scale, texture_offset;
in vec4 p3d_Vertex, p3d_Color; in vec2 p3d_MultiTexCoord0;
out vec2 uv; out vec3 wp; out vec4 vc;
void main(){ gl_Position = p3d_ModelViewProjectionMatrix*p3d_Vertex;
  wp = (p3d_ModelMatrix*p3d_Vertex).xyz; uv = p3d_MultiTexCoord0*texture_scale+texture_offset; vc = p3d_Color; }"""
FRAG = """#version 130
uniform sampler2D p3d_Texture0; uniform vec4 p3d_ColorScale;
uniform vec3 sun_dir, sun_col, amb, sky, cam_pos; uniform float water, clock, has_pbr;
uniform sampler2D normal_map, rough_map;
in vec2 uv; in vec3 wp; in vec4 vc; out vec4 o;
void main(){
  vec4 base = texture(p3d_Texture0,uv)*vc*p3d_ColorScale;
  vec3 n = normalize(cross(dFdx(wp),dFdy(wp)));
  if(water>0.5) n = normalize(n+vec3(sin(wp.x*.7+clock*2.)*.25,0.,cos(wp.z*.9+clock*1.6)*.25));
  float gloss = .35;
  if(has_pbr>0.5){
    vec3 p1 = dFdx(wp), p2 = dFdy(wp); vec2 t1 = dFdx(uv), t2 = dFdy(uv);
    vec3 a = cross(p2,n), b = cross(n,p1);
    vec3 T = a*t1.x+b*t2.x, B = a*t1.y+b*t2.y;
    float k = inversesqrt(max(max(dot(T,T),dot(B,B)),1e-12));
    n = normalize(mat3(T*k,B*k,n)*(texture(normal_map,uv).xyz*2.-1.));
    gloss = 1.-texture(rough_map,uv).r;
  }
  vec3 v = normalize(cam_pos-wp);
  float diff = max(dot(n,sun_dir),0.);
  float spec = pow(max(dot(reflect(-sun_dir,n),v),0.),mix(4.,64.,gloss))*(water>0.5?1.2:gloss*.7);
  float ao = mix(.72,1.,clamp(wp.y/2.5+step(.9,abs(n.y)),0.,1.));
  vec3 c = base.rgb*(amb*(.85+.15*n.y)+sun_col*diff)*ao + sun_col*spec;
  float fog = smoothstep(70.,260.,distance(cam_pos,wp));
  o = vec4(mix(c,sky,fog),base.a); }"""

MAPS = ["Southbound Coast","Palm Keys","Red Mesa","Pine Hills"]
#       time of day: sky, sun colour, ambient
DAY = [((255,150,130),(1.0,.65,.45),(.45,.38,.5)), ((135,200,245),(.85,.8,.7),(.55,.57,.62)),
       ((250,120,100),(1.0,.55,.4),(.45,.35,.45)), ((25,20,60),(.25,.3,.55),(.34,.3,.52))]

def build_maps(game):
    rng = random.Random(11)
    for k,(ground,tree,wall) in enumerate([((235,215,160),(30,160,90),(120,220,225)),
            ((200,110,60),(70,130,60),(235,190,140)), ((60,120,65),(25,85,50),(160,110,75))], 1):
        ox = 400*k
        Entity(model="plane", position=(ox,0,0), scale=170, color=rgb(*ground))
        Entity(model="plane", position=(ox,.03,0), scale=(10,1,156), color=rgb(55,55,62))
        for z in range(-72,75,8): Entity(model="cube", position=(ox,.06,z), scale=(.3,.02,3), color=color.white)
        for x,z in ((-24,30),(24,-15),(-30,-40),(32,45)):
            world.room(ox+x,z,10,8,5,rgb(*wall))
            world.block(ox+x,z+2,4,1,1.2,col=rgb(110,70,45))
        world.sign(ox,9,20,MAPS[k],color.white)
        for i in range(70):
            x,z = rng.choice((-1,1))*rng.uniform(42,75), rng.uniform(-75,75)
            h = rng.uniform(3,7)
            if k==2 and i%2:
                world.block(ox+x,z,rng.uniform(3,8),rng.uniform(2,11),rng.uniform(3,8),col=rgb(170,80,50)); continue
            if k==1:
                world.block(ox+x,z,.6,5,.6).visible = False; shapes.palm(ox+x,z); continue
            world.block(ox+x,z,.7,h,.7,col=rgb(110,75,45) if k!=2 else rgb(60,130,70))
            if k!=2:
                for j in range(3):
                    s = (3.6-j)*(1.2 if k==1 else 1)
                    Entity(model="cube", position=(ox+x,h*.6+j*1.1,z), rotation_y=j*30,
                           scale=(s,.35 if k==1 else 1,s), color=rgb(*tree))
        for kind,x,c in (("car",-8,(255,90,170)),("bike",7,(40,120,255)),("car",12,(250,220,60))):
            v = Vehicle(kind,ox+x,-5,rgb(*c)); game.cars.append(v); game.life.home_spots[id(v)] = (ox+x,-5)

class Gfx:
    def __init__(self, game):
        self.g, self.t, self.fancy = game, 0, True
        build_maps(game)
        for x in (-40,-16,16,40):          # street lamps and road markings
            for z in (-48,-12,20,58):
                if not world.blocked(x,z):
                    world.block(x,z,.25,5,.25,col=rgb(60,60,75))
                    Entity(model="sphere", position=(x,5.2,z), scale=.6, color=rgb(255,235,160))
        for x in range(-70,71,7): Entity(model="cube", position=(x,.04,-52), scale=(3,.02,.3), color=rgb(255,220,80))
        self.shader = Shader.make(Shader.SL_GLSL, VERT, FRAG)
        scene.set_shader_input("texture_scale", Vec2(1,1)); scene.set_shader_input("texture_offset", Vec2(0,0))
        scene.set_shader_input("water", 0.0)
        flat = Texture(Image.new("RGBA",(4,4),(128,128,255,255)))
        scene.setShaderInput("normal_map", flat._texture); scene.setShaderInput("rough_map", flat._texture)
        scene.set_shader_input("has_pbr", 0.0)
        maps = pbr_maps()
        for e in list(scene.entities):
            found = maps.get(id(e.texture)) if e.texture else None
            if found:
                e.setShaderInput("normal_map", found[0]._texture); e.setShaderInput("rough_map", found[1]._texture)
                e.set_shader_input("has_pbr", 1.0)
        camera.ui.setShaderOff(100)
        camera.clip_plane_far = 320
        scene.setShader(self.shader, 10)
        self.minimap()

    def toggle(self):
        self.fancy = not self.fancy
        if self.fancy: scene.setShader(self.shader, 10)
        else: scene.clearShader()
        self.g.hud.say("Fancy graphics "+("ON" if self.fancy else "OFF"))

    def minimap(self):
        self.images = []
        for k in range(4):
            im = Image.new("RGBA",(360,360),[(60,60,70),(200,180,130),(165,95,55),(50,100,55)][k]+(255,))
            d = ImageDraw.Draw(im)
            px = lambda x,z: ((x+90)*2, (78-z)*2)
            if k==0: d.rectangle((*px(-90,-81),360,360), fill=(30,140,190))
            else: d.rectangle((*px(-5,78),*px(5,-78)), fill=(70,70,75))
            for x,z,hx,hz,h in world.boxes:
                if abs(x-400*k)<100: d.rectangle((*px(x-400*k-hx,z+hz),*px(x-400*k+hx,z-hz)), fill=(225,215,230))
            self.images.append(Texture(im))
        self.map = Entity(parent=camera.ui, model="quad", position=(.72,-.27,0), scale=.28, texture=self.images[0])
        dot = lambda c,s: Entity(parent=camera.ui, model="circle", scale=s, color=c, z=-.1)
        self.me = Entity(parent=camera.ui, model="triangle", scale=.018, color=color.white, z=-.3)
        self.goal = dot(color.yellow,.016)
        self.dots = [dot(color.azure,.009) for i in range(30)]

    def place(self, e, x, z, k):
        lx = x-400*k
        e.enabled = abs(lx)<=90 and -102<=z<=78
        e.x, e.y = .72+lx/180*.28, -.27+(z+12)/180*.28

    def travel_menu(self):
        self.g.menu.show("TRAVEL", [(n,Func(self.travel,i)) for i,n in enumerate(MAPS)]+[("Back",self.g.phone)])

    def travel(self, k):
        g = self.g
        if g.mission or g.side: g.hud.say("Finish or cancel your job first"); return g.menu.close()
        v, h = g.ride, g.ctl.hero
        g.services.get_off(); g.services.drop_cab(); g.cops.clear()
        x,z = (400*k, -20) if k else (-12,-40)
        if v: v.position, v.speed, v.vel = (x,0,z), 0, Vec3(0,0,0)
        h.position = (x,0,z); g.menu.close(); g.hud.say("Welcome to "+MAPS[k])

    def update(self):
        g = self.g
        self.t += time.dt
        phase = (self.t/90)%4; i = int(phase); f = max(0,(phase-i)-.7)/.3
        mix = lambda n: [a+(b-a)*f for a,b in zip(DAY[i][n],DAY[(i+1)%4][n])]
        sky = mix(0)
        window.color = rgb(*[int(c) for c in sky])
        for name,val in (("sky",[c/255 for c in sky]),("sun_col",mix(1)),("amb",mix(2)),
                         ("cam_pos",camera.world_position),("sun_dir",Vec3(.5,.75,-.4).normalized())):
            scene.set_shader_input(name, PVec3(*val))
        scene.set_shader_input("clock", float(self.t))
        h = g.ctl.hero
        k = max(0,min(3,round(h.x/400)))
        for e in (self.map,self.me): e.enabled = not g.title
        if g.title:
            self.goal.enabled = False
            for d in self.dots: d.enabled = False
            return
        self.map.texture = self.images[k]
        self.place(self.me,h.x,h.z,k); self.me.rotation_z = h.rotation_y
        t = g.target()
        if t: self.place(self.goal,t[1],t[2],k)
        else: self.goal.enabled = False
        marks = [(u,color.red) for u in g.cops.units]+[(f,color.orange) for f in g.foes]+[(v,color.azure) for v in g.cars]
        for n,d in enumerate(self.dots):
            if n<len(marks):
                e,c = marks[n]; d.color = c; self.place(d,e.x,e.z,k)
            else: d.enabled = False
