# Cameras shared by before.py and after.py, in the look-test layout: bus lane centre y = 0, kerb y = -1.85,
# pavement towards -y at z = 0.14, bus front door at x = 2.85, "you" waiting at (2.85, -2.55).
CAMS = {
    # A = Reel 1's shot s03 (the shipped Reel 1 3D frame at 4.6 s), moved into this layout
    'A': dict(loc=(6.25, -7.3, 2.36), target=(2.4, -0.45, 1.75), lens=40, fstop=2.0, focus=(2.85, -2.55, 1.2), hdri_rot=270),
    # B = a low hero angle: bus front three-quarter, wet road, the street going away behind
    'B': dict(loc=(6.0, -5.0, 0.62), target=(1.9, -1.35, 1.25), lens=26, fstop=2.2, focus=(2.85, -2.55, 0.9), hdri_rot=180),
}
YOU = (2.85, -2.55, 0.14)
FRIEND = (4.05, -2.1, 0.14)
