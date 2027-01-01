import os
from PIL import Image, ImageDraw
os.makedirs("assets", exist_ok=True)
im = Image.new("RGBA", (256, 256))
d = ImageDraw.Draw(im)
d.polygon([(20,20),(236,20),(224,170),(128,248),(32,170)], fill=(25,10,45), outline=(255,40,150), width=10)
d.ellipse((68,55,188,175), fill=(255,190,40))
for y in (130,148,164): d.rectangle((60,y,196,y+6), fill=(25,10,45))
d.line([(120,215),(128,160),(142,105)], fill=(255,40,150), width=13)
for x,y in ((80,100),(95,70),(150,60),(200,90),(195,130)):
    d.polygon([(142,108),(x,y),((x+142)//2,(y+108)//2+18)], fill=(255,40,150))
im.save("assets/game_icon.ico", sizes=[(s,s) for s in (16,32,48,64,128,256)])
