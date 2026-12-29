"""The six Google Play pictures (1080x1920) from the phone tests' own screens. usage: python3 store/make_pictures.py <folder of store_*.png>"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
S=sys.argv[1]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"play"); W,H=1080,1920
F=lambda n,b=True: ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-%s.otf"%("Bold" if b else "Regular"),n)
P=[("store_1_watch","Back in stock?","You hear it first."),("store_3_product","Set your price.","Alerts only at or under your cap."),
   ("store_2_list","Pick what to watch","Products ready by year and set."),("store_6_alerts","You choose","which alerts reach you."),
   ("store_4_bought","Optional: let it buy","Never above the cap you set."),("store_7_stores","More than Amazon","Target, Walmart, Best Buy, GameStop.")]
for i,(n,a,b) in enumerate(P,1):
    im=Image.new("RGB",(W,H),(31,58,95)); d=ImageDraw.Draw(im)
    d.text(((W-d.textlength(a,font=F(70)))/2,80),a,font=F(70),fill="white"); d.text(((W-d.textlength(b,font=F(43,False)))/2,176),b,font=F(43,False),fill=(242,177,52))
    s=Image.open(os.path.join(S,n+".png")).convert("RGB"); s=s.crop((0,130,1080,2400)); w=840; h=int(s.height*w/1080); s=s.resize((w,h),Image.LANCZOS); x,y=(W-w)//2,285
    m=Image.new("L",(w,h),0); ImageDraw.Draw(m).rounded_rectangle((0,0,w,h+90),46,fill=255)
    d.rounded_rectangle((x-12,y-12,x+w+12,y+h+100),56,fill=(12,24,44)); im.paste(s,(x,y),m)
    im.save(f"{OUT}/restalker-store-{i}.png")
