# pipeline3d/props/textfit.py: every text drawn into a texture is measured against its paper (22 Dec 2026).
# Why: Reel 20's fine said KONTROLAFGIFT with the last letters off the slip's right edge. Nobody saw it on the small
# stills; Mads saw it in the finished render and the PC spent a night on the re-render. A texture is drawn in a few
# seconds in the cloud, so the bake itself now says when a text does not fit.
#
#   import textfit
#   d = textfit.draw(im, 'slip')                 # use it exactly like ImageDraw.Draw(im)
#   d.text((40, 60), 'KONTROLAFGIFT', font=f)    # measured against the image minus a 2 % margin
#   d.text((40, 60), 'KONTROLAFGIFT', font=f, box=(40, 0, 560, 200))   # ...or against a box of its own (x0, y0, x1, y1)
#   f = textfit.fit('KONTROLAFGIFT', F, 96, max_w=520)   # the largest size up to 96 px that is at most 520 px wide
#   textfit.report()                             # at the end of the bake: prints every overflow and exits 1 if there is one
#   textfit.sheet(paths, 'tex/_sheet.jpg')       # one picture of every texture, to look at before any render
# Needs Pillow, so cloud only (the baked PNGs are committed; Blender's Python on the PC has no Pillow).
import os, sys
from PIL import Image, ImageDraw

LOG = []            # one row per text drawn: dict(tex, text, bbox, limit, over)
MARGIN = 0.02       # share of the image's shorter side kept free at every edge when no box is given
_BBOX_KW = ('anchor', 'spacing', 'align', 'direction', 'features', 'language', 'stroke_width', 'embedded_color')


class Draw:
    """ImageDraw.Draw with a tape measure: text() is measured, then drawn as usual; every other call passes through"""
    def __init__(self, im, name='', margin=MARGIN):
        self.d = ImageDraw.Draw(im); self.name = name
        m = min(im.size) * margin
        self.safe = (m, m, im.size[0] - m, im.size[1] - m)

    def text(self, xy, s, font=None, box=None, **kw):
        bb = self.d.textbbox(xy, str(s), font=font, **{k: v for k, v in kw.items() if k in _BBOX_KW})
        lim = box or self.safe
        over = max(lim[0] - bb[0], lim[1] - bb[1], bb[2] - lim[2], bb[3] - lim[3], 0)
        LOG.append(dict(tex=self.name, text=str(s), bbox=tuple(round(x) for x in bb), limit=tuple(round(x) for x in lim), over=round(over, 1)))
        fill = kw.pop('fill', None)
        return self.d.text(xy, s, font=font, fill=fill, **kw)

    def __getattr__(self, k):
        return getattr(self.d, k)


def draw(im, name='', margin=MARGIN):
    return Draw(im, name, margin)


def fit(s, font_fn, size, max_w, min_share=0.6):
    """the font from font_fn(px) at the largest size <= `size` whose text is at most max_w wide. A text that would have
    to shrink under min_share of the asked size is too long for its place: that raises, because a heading at half
    size is a layout problem, not a fit."""
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    px = float(size)
    while px >= size * min_share:
        f = font_fn(px)
        if probe.textlength(str(s), font=f) <= max_w: return f
        px -= max(1.0, size * 0.02)
    raise ValueError('textfit: %r does not fit %d px even at %d %% of %d px' % (s, max_w, round(min_share * 100), size))


def problems():
    return [r for r in LOG if r['over'] > 0]


def report(strict=True):
    bad = problems()
    print('textfit: %d texts measured, %d outside their paper' % (len(LOG), len(bad)))
    for r in bad:
        print('  OVER %5.1f px  %-18s %r  bbox %s  limit %s' % (r['over'], r['tex'], r['text'], r['bbox'], r['limit']))
    if bad and strict: sys.exit(1)
    return bad


def sheet(paths, out, cell=360, cols=5):
    """contact sheet of textures on mid grey (white paper and dark screens both show their edges)"""
    paths = [p for p in paths if os.path.isfile(p)]
    if not paths: return None
    rows = (len(paths) + cols - 1) // cols
    S = Image.new('RGB', (cols * cell, rows * (cell + 26)), (118, 118, 118)); d = ImageDraw.Draw(S)
    for i, p in enumerate(paths):
        im = Image.open(p).convert('RGB'); im.thumbnail((cell - 16, cell - 16))
        x = (i % cols) * cell + (cell - im.size[0]) // 2; y = (i // cols) * (cell + 26) + (cell - im.size[1]) // 2
        S.paste(im, (x, y)); d.text(((i % cols) * cell + 8, (i // cols) * (cell + 26) + cell + 4), os.path.basename(p), fill=(255, 255, 255))
    S.save(out, quality=88)
    return out


# ---- the same question asked of a finished image (textures drawn elsewhere, e.g. a Reel's Remotion tex.ts) ----
def edge_ink(path, depth=3, thresh=60, bleed=0.25):
    """things cut off by the image's edge: [dict(edge, at, length, inward)] in pixels. On the outermost `depth` pixel
    lines of each edge, every stretch that differs from that edge's own background colour by more than `thresh` is
    followed inward. A header band or a rule that is meant to run off the paper goes on for a long way (more than
    `bleed` of the image); a letter cut by the edge stops within its own width. Only the short ones are returned."""
    import numpy as np
    im = Image.open(path).convert('RGBA'); a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]; out = []
    rgb = a[:, :, :3].copy(); rgb[a[:, :, 3] < 10] = -1000        # fully transparent = background, whatever its colour
    views = (('left', rgb), ('right', rgb[:, ::-1]), ('top', rgb.transpose(1, 0, 2)), ('bottom', rgb[::-1].transpose(1, 0, 2)))
    for edge, img in views:                                        # the edge is column 0; `at` runs along it (y, or x for top/bottom)
        n, m = img.shape[:2]
        strip = img[:, :depth]
        vis = strip[strip[:, :, 0] > -500]
        if len(vis) == 0: continue
        bg = np.median(vis, axis=0)
        ink = (np.abs(strip - bg).max(axis=2) > thresh) & (strip[:, :, 0] > -500)
        line = ink.any(axis=1)
        i = 0
        while i < n:
            if not line[i]: i += 1; continue
            j = i
            while j < n and line[j]: j += 1
            mid = (i + j) // 2
            row = (np.abs(img[mid] - bg).max(axis=1) > thresh) & (img[mid, :, 0] > -500)
            inward = int(np.argmin(row)) if not row.all() else m
            across = np.abs(img[mid, -1] - img[mid, 0]).max() < thresh / 2      # the same colour at the far edge: a band right across
            if inward < bleed * m and (j - i) < 0.5 * n and not across:
                out.append(dict(edge=edge, at=int(mid), length=int(j - i), inward=inward))
            i = j
    return out


def check_files(paths, strict=True):
    """edge_ink over finished textures; prints one line per image with something cut by an edge; exits 1 if any"""
    bad = 0
    for p in paths:
        hits = edge_ink(p)
        if hits:
            bad += 1
            print('CUT  %s: %s' % (os.path.basename(p), ', '.join('%s edge at %d (%d px long, %d px deep)' % (r['edge'], r['at'], r['length'], r['inward']) for r in hits[:6])))
    print('textfit: %d images checked, %d with something cut off by an edge' % (len(paths), bad))
    if bad and strict: sys.exit(1)
    return bad


if __name__ == '__main__':        # python3 textfit.py tex/*.png [--sheet out.jpg]
    args = sys.argv[1:]; sh = None
    if '--sheet' in args:
        k = args.index('--sheet'); sh = args[k + 1]; args = args[:k] + args[k + 2:]
    if sh: print(sheet(args, sh))
    check_files(args)
