from PIL import Image, ImageDraw
from math import sin
from pathlib import Path
import random

for i in [1,2]:
    p = Path(f'episodios/ep01/imagens/{i:03}.png')
    if p.exists():
        continue
    random.seed(8)
    im = Image.new('RGB',(1080,1920))
    d = ImageDraw.Draw(im)
    for y in range(1920):
        t = min(y/1080,1)**2
        d.line((0,y,1080,y),(int(10+186*t/i),int(18+81*t),int(50+55*t)))
    for _ in range(170):
        x,y=random.randrange(1080),random.randrange(810)
        d.ellipse((x,y,x+2,y+2),'ivory')
    d.ellipse((640,320,890,570),'#ffe4af')
    if i==1:
        d.polygon([(336,650),(1170,430),(1170,840)],'#ffce83')
        d.polygon([(230,645),(379,645),(440,1110),(170,1110)],'ivory')
        d.rectangle((220,555,390,671),'#172039')
        d.rectangle((242,566,369,647),'#fff5ae')
        d.polygon([(185,555),(305,467),(425,555)],'#b74039')
        for y in [750,930]:
            d.polygon([(220-(y-750)//7,y),(390+(y-750)//7,y),(400+(y-750)//7,y+75),(210-(y-750)//7,y+75)],'#b74039')
        d.polygon([(0,1010),(382,984),(780,1190),(0,1190)],'#171932')
    for j in range(36):
        pts=[(x,1090+j*27+25*sin(x/102+j*2)) for x in range(0,1090,5)]
        d.polygon(pts+[(1080,1920),(0,1920)],(6,70-j,99-j))
        d.line(pts,(28,127-j,145-j),4)
        for _ in range(6):
            x=random.gauss(750 if i==1 else 525,45+j*3)
            y=1090+j*27+random.randrange(17)
            d.line((x,y,x+random.randrange(15,80),y),'#ffc675',4)
    if i==2:
        for r in range(300,0,-1):
            a=(1-r/300)**3
            d.ellipse((540-r,1250-r,540+r,1250+r),(int(8+247*a),int(69+186*a),int(95+99*a)))
    im.save(p)

