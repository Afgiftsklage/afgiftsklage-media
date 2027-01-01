# draws blender/tex/scanner_en_*.png (the inspector's reader in English) with pipeline3d/props/bake_tex.py's own functions: python3 tools/scanner_en.py
import os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', ''); sys.path[:0] = [R + 'pipeline3d/props']
import bake_tex as B; from bake_tex import *
import textfit
B.FONT=R+'pipeline3d/longform/archivo.ttf'; from PIL import ImageFont
def _F(px,_f=B.FONT):
    f=ImageFont.truetype(_f,int(px))
    try: f.set_variation_by_axes([700,100])
    except Exception as e: pass
    return f
B.F=_F; B.OUT=R+'reels/long-en-public-transport/blender/tex'
_c=B.ctext; B.ctext=lambda d,cx,y,s,f,fill:_c(d,cx,y,{'Scan igen':'Scan again','Scan billet':'Scan ticket','QR-kode, kort eller telefon':'QR code, card or phone'}.get(s,s),f,fill)
_s=B.save
B.save=lambda im,n:_s(im,n.replace('scanner_','scanner_en_'))
_d=textfit.draw
class D:
    def __init__(s,d): s.d=d
    def __getattr__(s,k): return getattr(s.d,k)
    def text(s,xy,t,**k):
        if '▮' in t:
            x,y=xy
            for i in range(3): s.d.rectangle((x+14*i+8,y+18-5*i-2,x+14*i+16,y+22),fill=(244,246,248))
            return
        return s.d.text(xy,'18:24' if t=='09:41' else t,**k)
textfit.draw=lambda im,n:D(_d(im,n))
B.scanner_scan()
B.scanner_screen('scanner_ok',GREEN,'Valid',[('Ticket','Adult, 2 zones'),('Valid until','18:51'),('Checked','18:24')])
B.scanner_screen('scanner_bad',RED,'Not valid',[('Ticket',"Can't be scanned"),('Code','Not readable'),('Checked','18:24')])
print(textfit.report(strict=False))
