# photo_frame.py <still.jpg> : crops the frozen photo frame (camera "4 the photo", e.g. `shots.py -- still 40 32 photo@16.1`)
# to the desk print's 5:4 (700x560) -> tex/src/photo-frame.jpg; `node ../remotion/bake.mjs` then draws it into
# tex/photo.png with the "Tegnet af os" label. Cloud only (PIL); the PC never runs this, it gets the baked PNG.
import sys
from PIL import Image
X0, X1, Y0 = 0.14, 1.0, 0.255           # man, dog on his lap and the empty bag on the window seat
im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size
w = (X1 - X0) * W; h = w * 560 / 700
box = (round(X0 * W), round(Y0 * H), round(X0 * W + w), round(Y0 * H + h))
im.crop(box).resize((700, 560), Image.LANCZOS).save('tex/src/photo-frame.jpg', quality=92)
print('photo-frame', box, '->', 'tex/src/photo-frame.jpg')
