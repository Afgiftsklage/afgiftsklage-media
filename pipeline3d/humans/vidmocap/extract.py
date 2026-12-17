"""Phone video -> body + hand landmarks per frame (MediaPipe Pose + Hand Landmarker, Apache-2.0, runs on CPU).

  python -I extract.py <video> <out.json> [--start s] [--end s] [--models dir]

Writes {fps, frames: [{t, pose: [[x,y,z,vis]*33] | null, img, hands: {'l': [[x,y,z]*21], 'r': ...}, chi, face}]} in MediaPipe's
world coordinates (metres; pose: origin between the hips; hands: origin at the hand's centre; both in the camera's
axes: x image-right, y image-down, z away from the camera). 'l'/'r' are the PERSON's hands: each hand goes to the body
wrist it sits on in the image (MediaPipe's own hand labels assume a mirrored selfie image; they are only used, swapped
unless --selfie, when no body was found). Smoothing and retargeting happen in clip.py (no Blender needed for either).
Models (download once):
  https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
  https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task
    (optional: head turn from the face's own 4x4 transform, much steadier than nose vs ears)
"""
import argparse, json, os, sys

def chirality(li, w, h):
    """which way the palm turns in the IMAGE: sine of the angle wrist->index knuckle to wrist->little knuckle (pixels).
    The image is reliable where MediaPipe's 3D hand depth can come out mirrored; clip.py flips such hands."""
    ax, ay = (li[5].x - li[0].x) * w, (li[5].y - li[0].y) * h
    bx, by = (li[17].x - li[0].x) * w, (li[17].y - li[0].y) * h
    n = ((ax * ax + ay * ay) * (bx * bx + by * by)) ** 0.5
    return round((ax * by - ay * bx) / n, 4) if n > 0 else 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('out')
    ap.add_argument('--start', type=float, default=0.0); ap.add_argument('--end', type=float, default=1e9)
    ap.add_argument('--models', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--selfie', action='store_true')
    ap.add_argument('--rotate', type=int, default=0, help='turn frames 90/180/270 deg clockwise first')
    a = ap.parse_args()
    import cv2, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    mode = vision.RunningMode.VIDEO
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(a.models, 'pose_landmarker_heavy.task')),
        running_mode=mode, num_poses=1, min_pose_detection_confidence=0.5, min_tracking_confidence=0.5))
    def mk_hand(n):
        return vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(a.models, 'hand_landmarker.task')),
            running_mode=mode, num_hands=n, min_hand_detection_confidence=0.3, min_tracking_confidence=0.3))
    fpath = os.path.join(a.models, 'face_landmarker.task')
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=fpath), running_mode=mode, num_faces=1,
        output_facial_transformation_matrixes=True)) if os.path.exists(fpath) else None
    hand = mk_hand(2)                                  # whole frame (close-ups)
    crop_hand = {'l': mk_hand(1), 'r': mk_hand(1)}     # one per side, on a crop round that body wrist (hands far away)
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    rot = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}.get(a.rotate)
    frames = []; i = 0
    while True:
        ok, img = cap.read()
        if not ok: break
        t = i / fps; i += 1
        if t < a.start: continue
        if t > a.end: break
        if rot is not None: img = cv2.rotate(img, rot)
        im = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        ms = int(round(t * 1000))
        pr = pose.detect_for_video(im, ms); hr = hand.detect_for_video(im, ms)
        f = {'t': round(t - a.start, 4), 'pose': None, 'hands': {}, 'img': None, 'chi': {}, 'hl': {}, 'face': None}

        H, Wd = img.shape[:2]
        if pr.pose_world_landmarks:
            f['pose'] = [[p.x, p.y, p.z, getattr(p, 'visibility', 1.0) or 0.0] for p in pr.pose_world_landmarks[0]]
            f['img'] = [[p.x, p.y] for p in pr.pose_landmarks[0]]          # normalised image coords (for root motion)
        for lm, li, hd in zip(hr.hand_world_landmarks or [], hr.hand_landmarks or [], hr.handedness or []):
            if f['img']:          # which of the body's wrists (pose 15 = left, 16 = right) this hand sits on
                w = li[0]
                dl = (w.x - f['img'][15][0]) ** 2 + (w.y - f['img'][15][1]) ** 2
                dr = (w.x - f['img'][16][0]) ** 2 + (w.y - f['img'][16][1]) ** 2
                lab, sc = ('l', dr - dl) if dl < dr else ('r', dl - dr)
            else:                 # no body: MediaPipe's own label (it assumes a mirrored selfie image)
                lab = hd[0].category_name.lower()[0]; sc = hd[0].score
                if not a.selfie: lab = 'r' if lab == 'l' else 'l'
            if lab not in f['hands'] or sc > f['hands'][lab][1]:
                f['hands'][lab] = ([[p.x, p.y, p.z] for p in lm], sc); f['chi'][lab] = chirality(li, Wd, H)
                f['hl'][lab] = hd[0].category_name.lower()[0]      # MediaPipe's own (selfie-mirrored) label
        if face is not None and f['img']:   # head turn: face landmarker on a square crop round the head (any distance)
            hx, hy = f['img'][0][0] * Wd, f['img'][0][1] * H
            ew = ((f['img'][7][0] - f['img'][8][0]) ** 2 * Wd * Wd + (f['img'][7][1] - f['img'][8][1]) ** 2 * H * H) ** 0.5
            sw = ((f['img'][11][0] - f['img'][12][0]) ** 2 * Wd * Wd + (f['img'][11][1] - f['img'][12][1]) ** 2 * H * H) ** 0.5
            half = max(32.0, 1.6 * ew, 0.7 * sw)
            x0, y0 = int(max(0, hx - half)), int(max(0, hy - half)); x1, y1 = int(min(Wd, hx + half)), int(min(H, hy + half))
            if x1 - x0 >= 16 and y1 - y0 >= 16:
                crop = cv2.resize(img[y0:y1, x0:x1], (384, 384), interpolation=cv2.INTER_CUBIC)
                fr_ = face.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), ms)
                if fr_.facial_transformation_matrixes:
                    f['face'] = [[round(float(v), 5) for v in row] for row in fr_.facial_transformation_matrixes[0]]
        if f['img']:              # a hand the whole-frame pass missed: look again on a crop round its wrist
            for lab, (iw, ie, ii) in (('l', (15, 13, 19)), ('r', (16, 14, 20))):
                if lab in f['hands']: continue
                wx, wy = f['img'][iw][0] * Wd, f['img'][iw][1] * H
                ex, ey = f['img'][ie][0] * Wd, f['img'][ie][1] * H
                fx, fy = f['img'][ii][0] * Wd, f['img'][ii][1] * H
                cx, cy = (wx + fx) / 2, (wy + fy) / 2
                half = max(24.0, 0.9 * ((wx - ex) ** 2 + (wy - ey) ** 2) ** 0.5)
                x0, y0 = int(max(0, cx - half)), int(max(0, cy - half)); x1, y1 = int(min(Wd, cx + half)), int(min(H, cy + half))
                if x1 - x0 < 8 or y1 - y0 < 8: continue
                crop = cv2.resize(img[y0:y1, x0:x1], (256, 256), interpolation=cv2.INTER_CUBIC)
                ci = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                cr = crop_hand[lab].detect_for_video(ci, ms)
                if cr.hand_world_landmarks:
                    f['hands'][lab] = ([[p.x, p.y, p.z] for p in cr.hand_world_landmarks[0]], 0.0)
                    f['chi'][lab] = chirality(cr.hand_landmarks[0], x1 - x0, y1 - y0)
                    f['hl'][lab] = cr.handedness[0][0].category_name.lower()[0]
        f['hands'] = {k: v[0] for k, v in f['hands'].items()}
        frames.append(f)
    for d in [pose, hand, face] + list(crop_hand.values()):
        if d is not None: d.close()
    json.dump({'fps': fps, 'src': os.path.basename(a.video), 'frames': frames}, open(a.out, 'w'))
    n = len(frames); np_ = sum(1 for f in frames if f['pose']); nl = sum(1 for f in frames if 'l' in f['hands']); nr = sum(1 for f in frames if 'r' in f['hands'])
    print('EXTRACT %s: %d frames @ %.2f fps, body %d, left hand %d, right hand %d' % (a.out, n, fps, np_, nl, nr))

if __name__ == '__main__':
    main()
