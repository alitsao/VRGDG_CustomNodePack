"""Find one chosen person among several people in a finished MiniMax H3 pass 1. Used by the multi-person face fix.

Every face is compared with pictures of the person. Faces are first joined into tracks (one head, followed through a
shot), because a whole track is much easier to recognize than one small face. No ComfyUI imports. Pictures are RGB float
arrays from 0 to 1. A face is (left, top, width, height, score).
"""

from concurrent.futures import ThreadPoolExecutor
import re

import cv2
import numpy as np

try:
    from . import h3_face_pass_core as core
except ImportError:          # the tests import this file without a package
    import h3_face_pass_core as core

TILE = 640                 # picture size of the face finder
FACE = .5                  # lowest score of a face
SMALLEST = 10              # smallest face in pixels
FACE_POINTS = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]])
SURE = .45                 # likeness of a track that is the person without a doubt
MAYBE = .28                # likeness a track needs when the rest of the video speaks for it
CLEAR = .35                # from here on it does not matter that somebody else in the video looks alike
DOUBT = .15                # below this it is somebody else, whatever the rest says
GAP = 10                   # frames a face can be gone and still be the same track
TURN = 24                  # frames a head can be turned away and still gets the new hair
LARGE = 280                # face height at 1080p from which the normal pass 2 can look better
SHORT = 6                  # tracks with fewer frames are not named in the check picture
CHANGE = .3                # likeness of a track before and after a moment, below which it went over to another head
REAL = .75                 # usual score of a track that is a face; hands, balls and windows stay below
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


# ------------------------------------------------------------------ faces and recognition

def _unit(vector):
    return vector / (np.linalg.norm(vector) + 1e-9)


def _positions(length):
    """Where the 640 wide tiles of a picture start, with at least 160 pixels in common."""
    if length <= TILE:
        return [0]
    count = int(np.ceil((length - TILE) / (TILE - 160))) + 1
    return [round(value) for value in np.linspace(0, length - TILE, count)]


def _yunet(net, tile):
    """All faces of a 640 x 640 BGR tile: left, top, width, height, five points (x, y), score."""
    names = [output.name for output in net.get_outputs()]
    out = dict(zip(names, net.run(None, {net.get_inputs()[0].name: tile.transpose(2, 0, 1)[None].astype(np.float32)})))
    faces = []
    for step in (8, 16, 32):
        score = np.sqrt(np.clip(out[f"cls_{step}"][0, :, 0], 0, 1) * np.clip(out[f"obj_{step}"][0, :, 0], 0, 1))
        for i in np.flatnonzero(score >= FACE):
            row, column = divmod(int(i), TILE // step)
            box, points = out[f"bbox_{step}"][0, i], out[f"kps_{step}"][0, i].reshape(5, 2)
            w, h = float(np.exp(box[2])) * step, float(np.exp(box[3])) * step
            x, y = (column + float(box[0])) * step - w / 2, (row + float(box[1])) * step - h / 2
            faces.append(np.concatenate([[x, y, w, h], ((points + [column, row]) * step).ravel(), [score[i]]]))
    return faces


def _overlap(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    return w * h / min(a[2] * a[3], b[2] * b[3])


def _shaped(face):
    """False for boxes that are far too narrow or wide for a head."""
    return .5 <= face[2] / face[3] <= 1.35


def find_faces(net, picture):
    """Faces of a BGR picture, tiny ones in an enlarged copy and big ones in a reduced copy, best first."""
    height, width = picture.shape[:2]
    found = []
    for long_side in (2560, 1280, 640):
        scale = long_side / max(height, width)
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        big = cv2.resize(picture, size, interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
        for top in _positions(size[1]):
            for left in _positions(size[0]):
                part = big[top:top + TILE, left:left + TILE]
                h, w = part.shape[:2]
                if (h, w) != (TILE, TILE):
                    part = cv2.copyMakeBorder(part, 0, TILE - h, 0, TILE - w, cv2.BORDER_CONSTANT)
                for face in _yunet(net, part):
                    x, y, fw, fh = face[:4]
                    if (left and x < 3 or top and y < 3 or left + w < size[0] and x + fw > w - 3 or top + h < size[1] and y + fh > h - 3):
                        continue                          # cut off by the tile, whole in the next one
                    face[[0, 4, 6, 8, 10, 12]] += left
                    face[[1, 5, 7, 9, 11, 13]] += top
                    face[:14] /= scale
                    if min(face[2], face[3]) >= SMALLEST and _shaped(face):
                        found.append(face)
    kept = []
    for face in sorted(found, key=lambda item: -item[14]):
        if all(_overlap(face, other) < .45 for other in kept):
            kept.append(face)
    return kept


def face_vector(net, picture, face):
    """What makes this face recognizable, as a vector of length 1 (SFace)."""
    points = np.asarray(face[4:14], np.float64).reshape(5, 2)
    a, b = points - points.mean(0), FACE_POINTS - FACE_POINTS.mean(0)
    u, s, v = np.linalg.svd(b.T @ a / 5)                  # the best turn and size without mirroring (Umeyama)
    flip = np.array([1.0, np.sign(np.linalg.det(u) * np.linalg.det(v)) or 1.0])
    turn = u @ np.diag(flip) @ v
    scale = float((s * flip).sum() / (a.var(0).sum() + 1e-9))
    move = FACE_POINTS.mean(0) - scale * turn @ points.mean(0)
    crop = cv2.warpAffine(picture, np.hstack([scale * turn, move[:, None]]), (112, 112), flags=cv2.INTER_LINEAR)
    result = net.run(None, {net.get_inputs()[0].name: crop[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32)})[0]
    return _unit(result.ravel().astype(np.float64))


def look_at(frames, finder, recognizer, report=None):
    """(faces, vectors) of every frame. A face is (left, top, width, height, score)."""
    def look(frame):
        picture = core._bgr(frame)
        faces = find_faces(finder, picture)
        return ([(*map(float, face[:4]), float(face[14])) for face in faces],
                [face_vector(recognizer, picture, face) for face in faces])

    with ThreadPoolExecutor(2) as pool:                   # the face finder already uses several cores by itself
        found, vectors = [], []
        for faces, looks in pool.map(look, frames):
            found.append(faces)
            vectors.append(looks)
            if report:
                report(len(found))
    return found, vectors


def reference_vectors(pictures, finder, recognizer):
    """One vector for every clear face in the pictures of the person. ``pictures``: RGB pictures from 0 to 1."""
    vectors = []
    for picture in pictures:
        k = min(1, 1600 / max(picture.shape[:2]))
        small = cv2.resize(picture[..., :3], None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else picture
        bgr = core._bgr(small)
        faces = [face for face in find_faces(finder, bgr) if face[14] >= .7 and face[3] >= 40]
        tall = max((face[3] for face in faces), default=0)
        vectors += [face_vector(recognizer, bgr, face) for face in faces if face[3] >= .3 * tall]
    return vectors


# ------------------------------------------------------------------ tracks

def _distance(old, new):
    """0 for the same place and size, above 1 for another head."""
    size = max(old[3], new[3], 12)
    moved = np.hypot(old[0] + old[2] / 2 - new[0] - new[2] / 2, old[1] + old[3] / 2 - new[1] - new[3] / 2) / size
    return float(moved + .8 * abs(np.log(new[3] / old[3])))


def _pieces(track):
    """Cut a track where it goes over to another head, for example when somebody walks past behind the person."""
    looks, length = track["vectors"], len(track["frames"])
    best, cut = CHANGE, 0
    for i in range(3, length - 2):
        before = [vector for vector in looks[max(0, i - 6):i] if vector is not None]
        after = [vector for vector in looks[i:i + 6] if vector is not None]
        if before and after:
            same = float(_unit(sum(before)) @ _unit(sum(after)))
            if same < best:
                best, cut = same, i
    if not cut:
        return [track]
    parts = [{key: track[key][part] for key in ("frames", "faces", "vectors")} for part in (slice(0, cut), slice(cut, None))]
    return [piece for part in parts for piece in _pieces(part)]


def link(found, vectors, a, z):
    """Join the faces of frames a to z into tracks: {"frames": [...], "faces": [...], "vectors": [...]}, longest first."""
    tracks = []
    for i in range(a, z):
        pairs = []
        for t, track in enumerate(tracks):
            gone = i - track["frames"][-1]
            if gone > GAP:
                continue
            for f, face in enumerate(found[i]):
                far = _distance(track["faces"][-1], face)
                if far > .9 + .12 * (gone - 1):
                    continue
                old, new = track["last"], vectors[i][f]
                same = 0 if old is None or new is None else float(old @ new)
                if same < .15 and far > .35:      # the place fits badly and the face is a different one
                    continue
                pairs.append((far - .5 * same, t, f))
        used_tracks, used_faces = set(), set()
        for _, t, f in sorted(pairs):
            if t in used_tracks or f in used_faces:
                continue
            used_tracks.add(t)
            used_faces.add(f)
            track = tracks[t]
            track["frames"].append(i)
            track["faces"].append(found[i][f])
            track["vectors"].append(vectors[i][f])
            if vectors[i][f] is not None:
                track["last"] = vectors[i][f]
        for f, face in enumerate(found[i]):
            if f not in used_faces:
                tracks.append({"frames": [i], "faces": [face], "vectors": [vectors[i][f]], "last": vectors[i][f]})
    tracks = [piece for track in tracks for piece in _pieces(track)]
    return sorted(tracks, key=lambda track: (-len(track["frames"]), track["frames"][0], track["faces"][0][0]))


def track_vector(track):
    """The average look of a track. Bigger and surer faces count more."""
    items = [(vector, min(face[3], 120) * face[4] ** 2) for vector, face in zip(track["vectors"], track["faces"]) if vector is not None]
    if not items:
        return None
    return _unit(sum(vector * weight for vector, weight in items))


def _is_face(track):
    return len(track["frames"]) >= SHORT and float(np.median([face[4] for face in track["faces"]])) >= REAL


def _likeness(vector, gallery):
    return -1.0 if vector is None or not len(gallery) else float(np.max(np.asarray(gallery) @ vector))


def _best_chain(tracks, value):
    """The tracks of one person: at most one at a time, with the highest total value."""
    order = sorted((t for t in range(len(tracks)) if value[t] > 0), key=lambda t: tracks[t]["frames"][-1])
    best = []                                   # for every track in order: (total, chain that ends with it)
    for n, t in enumerate(order):
        start, total, chain = tracks[t]["frames"][0], 0.0, []
        for m in range(n):
            if tracks[order[m]]["frames"][-1] < start and best[m][0] > total:
                total, chain = best[m]
        best.append((total + value[t] * len(tracks[t]["frames"]), chain + [t]))
    return max(best, key=lambda item: item[0])[1] if best else []


def parse_picks(text):
    """'2=B, 5=A+C, 7=none' -> {2: 'B', 5: 'AC', 7: ''}"""
    picks = {}
    for number, letters in re.findall(r"(\d+)\s*[=:]\s*(none|[a-z](?:\s*\+\s*[a-z])*)\b", text or "", re.I):
        picks[int(number)] = "" if letters.lower() == "none" else re.sub(r"[^A-Z]", "", letters.upper())
    rest = re.sub(r"(\d+)\s*[=:]\s*(none|[a-z](?:\s*\+\s*[a-z])*)\b", "", text or "", flags=re.I)
    if re.search(r"\w", rest):
        raise ValueError(f"pick_person: write shot = letter, for example 2=B, 5=none. Not understood: {rest.strip(' ,;')}")
    return picks


def choose(shots, references, picks=None):
    """Which tracks are the person. ``shots`` is a list of track lists.

    Two rounds: first the tracks that clearly look like the reference pictures. They then help as extra pictures, taken
    in the light and angles of this video, to recognize the person in the harder shots. People seen at the same time as
    the person are remembered as somebody else.
    """
    picks = picks or {}
    vectors = [[track_vector(track) for track in tracks] for tracks in shots]
    likeness = [[_likeness(vector, references) for vector in row] for row in vectors]
    names = []
    for row, tracks in zip(likeness, shots):
        named = sorted((t for t in range(len(tracks)) 
                        if _is_face(tracks[t]) or len(tracks[t]["frames"]) >= SHORT and row[t] >= DOUBT), key=lambda t: -row[t])
        names.append({t: LETTERS[n] for n, t in enumerate(named[:len(LETTERS)])})

    def picked(k):
        return None if k + 1 not in picks else [t for t, letter in names[k].items() if letter in picks[k + 1]]

    for k in range(len(shots)):
        for letter in picks.get(k + 1, ""):
            if letter not in names[k].values():
                raise ValueError(f"pick_person: shot {k + 1} has no face {letter}. Look at the letters in the check picture.")

    own, other = list(references), []
    for k, tracks in enumerate(shots):
        chain = picked(k)
        if chain is None:
            chain = _best_chain(tracks, [score - SURE for score in likeness[k]])
        busy = {i for t in chain for i in tracks[t]["frames"]}
        for t, track in enumerate(tracks):
            if vectors[k][t] is None or len(track["frames"]) < SHORT:
                continue
            if t in chain:
                own.append(vectors[k][t])
            elif chain and len(busy & set(track["frames"])) >= SHORT:
                other.append(vectors[k][t])

    result = []
    for k, tracks in enumerate(shots):
        chain, value = picked(k), []
        for t, vector in enumerate(vectors[k]):
            like, strange = likeness[k][t], _likeness(vector, other)
            helped = max(like, .9 * _likeness(vector, own[len(references):]))
            needed = MAYBE if like >= CLEAR else max(MAYBE, strange + .05)
            value.append(-1 if like < DOUBT and helped < SURE else helped - needed)
        if chain is None:
            chain = _best_chain(tracks, value)
        length = sum(len(tracks[t]["frames"]) for t in chain)
        best = max((likeness[k][t] for t in chain), default=-1.0)
        result.append({"chain": chain, "names": names[k], "likeness": likeness[k], "best": best, "frames": length,
                       "picked": k + 1 in picks, "sure": best >= SURE})
    return result


# ------------------------------------------------------------------ plan

def make_person_plan(frames, prompt, found, vectors, references, size=1024, zoom=2.4, picks=None, jump=None):
    """Like ``h3_face_pass_core.make_plan``, but the square follows the chosen person and knows where everybody else is."""
    count = len(frames)
    jump = core.frame_jumps(frames) if jump is None else jump
    starts = [shot["start"] for shot in core.parse_prompt(prompt)[0]][1:]
    cuts = core.find_cuts(jump, starts if starts and None not in starts else [])
    edges = [0] + [cut for cut, _ in cuts] + [count]
    if picks and max(picks) > len(edges) - 1:
        raise ValueError(f"pick_person: this video has {len(edges) - 1} shots, there is no shot {max(picks)}.")
    shots = [link(found, vectors, a, z) for a, z in zip(edges, edges[1:])]
    chosen = choose(shots, references, picks)

    own, others, force = [[] for _ in range(count)], [[] for _ in range(count)], set()
    for number, (tracks, pick) in enumerate(zip(shots, chosen), 1):
        for t, track in enumerate(tracks):
            mine = t in pick["chain"]
            if mine or _is_face(track):
                for i, face in zip(track["frames"], track["faces"]):
                    (own if mine else others)[i].append(face)
        if pick["frames"] >= 8:
            force.add(number)
    # The person is known here, so a face that is hard to see still counts: small, turned away or half covered.
    sure = [[(*face[:4], max(face[4], .6)) for face in faces] for faces in own]
    plan = core.make_plan(frames, prompt, sure, size, zoom, force, jump)

    weight = np.zeros(count, np.float32)
    for number, (shot, tracks, pick) in enumerate(zip(plan["shots"], shots, chosen), 1):
        shot["face"] = shot["face"] and number in force
        shot.update(size=shot["size"] if shot["face"] else "NO FACE", person=pick["best"], sure=pick["sure"], picked=pick["picked"],
                    letters="".join(sorted(pick["names"].get(t, "") for t in pick["chain"])),
                    tracks=[dict(letter=letter, frames=tracks[t]["frames"], faces=tracks[t]["faces"], like=pick["likeness"][t],
                                 person=t in pick["chain"]) for t, letter in pick["names"].items()])
        if shot["face"]:
            seen = sorted(i for t in pick["chain"] for i in tracks[t]["frames"])
            weight[shot["a"]:shot["z"]] = _visible(seen, shot["a"], shot["z"])
            weight[shot["a"]:shot["on"]] = 0            # the square is not steady yet
            here = set(seen)
            for i in range(shot["a"], shot["z"]):
                if i not in here and _covered(plan["boxes"][i], zoom, others[i]):
                    weight[i] = 0
            shot["on"] = shot["a"] + int(np.argmax(weight[shot["a"]:shot["z"]] > 0))
    plan.update(others=others, weight=weight, zoom=zoom)
    return plan


def _covered(box, zoom, others):
    """True when somebody else's head is where the face of the person should be."""
    x, y, s = box
    return any(np.hypot(face[0] + face[2] / 2 - x - s / 2, face[1] + face[3] / 2 - y - .47 * s) < .9 * max(s / zoom, face[3])
               for face in others)


def _visible(seen, a, z):
    """1 while the person is there, 0 where the face is gone for long, with a short fade in between.

    A short gap is a head that turns: the square stays on it and the new hair and head stay in.
    """
    on = np.zeros(z - a, bool)
    last = None
    for i in seen:
        on[(i if last is None or i - last > TURN else last) - a:i - a + 1] = True
        last = i
    if seen[0] - a <= core.LATE_FACE:
        on[:seen[0] - a] = True
    if z - seen[-1] <= core.LATE_FACE:
        on[seen[-1] - a:] = True
    weight = on.astype(np.float32)
    for step in range(1, 5):                              # fade out inside the visible part
        beside = np.zeros_like(on)
        beside[step:] |= on[step:] & ~on[:-step]
        beside[:-step] |= on[:-step] & ~on[step:]
        weight[beside] = np.minimum(weight[beside], step / 5)
    return weight


def person_list(plan):
    """What was found in every shot, for the user."""
    def clock(frame):
        return f"{int(frame / core.FPS // 60)}:{frame / core.FPS % 60:05.2f}"

    lines = []
    for number, shot in enumerate(plan["shots"], 1):
        line = f"Shot {number}: {clock(shot['a'])} to {clock(shot['z'])}  "
        if shot["face"]:
            line += f"{shot['size']}  FACE FIX on {'+'.join(shot['letters']) or 'the person'}, about {shot['height']} px tall at 1080p"
            line += "  (your pick)" if shot["picked"] else ""
        elif shot["picked"]:
            line += "keeps the normal pass 2  (your pick)"
        else:
            line += "the person was not found, keeps the normal pass 2"
        faces = ", ".join(f"{track['letter']} {max(0, track['like']):.2f}" for track in shot["tracks"][:5])
        faces += f", {len(shot['tracks']) - 5} more below that" if len(shot["tracks"]) > 5 else ""
        line += f"\n        Faces and how much they look like the person: {faces}" if faces else "\n        No faces in this shot."
        if shot["face"] and not shot["picked"] and not shot["sure"]:
            line += f"\n        <- CHECK THIS ONE. If the yellow square is on the wrong person, write for example {number}=B in pick_person"
        if shot["face"] and shot["height"] >= LARGE:
            line += "\n        <- This face is already large. Compare this shot with the NORMAL video, which can look better here."
        elif not shot["face"] and not shot["picked"] and faces:
            line += f"\n        <- if the person is in this shot, write for example {number}=A in pick_person"
        lines.append(line)
    lines.append("\nThe letters are in the check picture. Yellow is repaired, blue stays as it is."
                 "\nWatch the FACE FIX video. If a shot looks wrong, put its number in skip_shots, or cut that shot from the NORMAL "
                 "video over it in your editor. Both videos have the same length and timing.")
    return "\n".join(lines)


def person_sheet(plan, frames):
    """Four moments of every shot: the person in yellow, everybody else in blue, each with a letter."""
    ratio, rows = 270 / plan["height"], []
    wide = round(plan["width"] * ratio)
    for number, shot in enumerate(plan["shots"], 1):
        a, z, row = shot["a"], shot["z"], []
        edge = min(2, (z - a) // 3)
        for i in np.linspace(a + edge, z - 1 - edge, 4).astype(int):
            picture = cv2.resize(core._bgr(frames[i]), (wide, 270), interpolation=cv2.INTER_AREA)
            if shot["face"] and plan["weight"][i] > 0:
                x, y, s = plan["boxes"][i] * ratio
                cv2.rectangle(picture, (int(x), int(y)), (int(x + s) - 1, int(y + s) - 1), (0, 220, 255), 2)
            for track in shot["tracks"]:
                if i in track["frames"]:
                    x, y, w, h = (value * ratio for value in track["faces"][track["frames"].index(i)][:4])
                    colour = (0, 220, 255) if track["person"] else (255, 140, 40)
                    if not track["person"]:
                        cv2.rectangle(picture, (int(x), int(y)), (int(x + w), int(y + h)), colour, 1)
                    place = (int(max(0, x + w / 2 - 6)), int(max(14, y - 5)))
                    cv2.putText(picture, track["letter"], place, 0, .6, (0, 0, 0), 4)
                    cv2.putText(picture, track["letter"], place, 0, .6, colour, 2)
            row.append(picture)
        row = np.hstack(row)
        text = f"shot {number}  {'FIX ' + '+'.join(shot['letters']) if shot['face'] else 'keep normal'}"
        cv2.putText(row, text, (6, 262), 0, .6, (0, 0, 0), 4)
        cv2.putText(row, text, (6, 262), 0, .6, (0, 255, 0), 2)
        rows.append(row)
    return np.vstack(rows)[..., ::-1].astype(np.float32) / 255


# ------------------------------------------------------------------ prompt

def _plain(text):
    return re.sub(r"[^\w]+", " ", re.sub(r"\[[^\]]*\]", " ", text)).strip().lower()


def person_prompt(plan, prompt, person="woman", pictures=2, character="", place="", look="", shot_notes="", lyric_times=True, others_say=""):
    """``h3_face_pass_core.face_prompt`` for a video with more people. Lines of somebody else never reach this person's mouth."""
    other = [_plain(line) for line in others_say.splitlines() if _plain(line)]
    used = set()

    def cue(match):
        words = f" {_plain(match.group(3))} "
        hit = [line for line in other if f" {line} " in words]
        used.update(hit)
        return "" if hit else match.group(0)

    own_prompt = core.CUE.sub(cue, prompt or "")
    missing = [line for line in other if line not in used]
    if missing:
        raise ValueError(f"others_say: these words are not between <d> and </d> in your prompt: {'; '.join(missing)}")
    text = core.face_prompt(plan, own_prompt, person, pictures, character, place, look, shot_notes, lyric_times)
    person = person.strip() or "person"
    text = text.replace(f"character sheet of the {person}, the only person in the video", f"character sheet of the {person}", 1)
    text = text.replace(f"The {person} from <Picture 1> is alone", f"The {person} from <Picture 1> is", 1)
    return text.replace("\n\ndetailed_description:\n", " Anybody else who comes into the picture keeps their own face and hair."
                        "\n\ndetailed_description:\n", 1)


# ------------------------------------------------------------------ paste

def keep_person(plan, i):
    """1 where the square belongs to the person, 0 on other people's faces, as a small square picture for frame i."""
    x, y, s = plan["boxes"][i]
    shot = next(shot for shot in plan["shots"] if shot["a"] <= i < shot["z"])
    grid = (np.arange(256, dtype=np.float32) + .5) * s / 256
    px, py = np.meshgrid(x + grid, y + grid)
    tall, cx, cy = s / plan["zoom"], x + s / 2, y + .47 * s
    own = np.hypot(px - cx, py - cy) / tall
    keep = np.ones((256, 256), np.float32)
    for j in range(max(shot["a"], i - 3), min(shot["z"], i + 4)):
        for left, top, w, h in (face[:4] for face in plan["others"][j]):
            ox, oy = left + w / 2, top + h / 2
            if np.hypot(ox - cx, oy - cy) < .45 * tall:   # the person's own face, found twice
                continue
            far = np.hypot(px - ox, py - oy) / (max(w, h) * .95)
            keep = np.minimum(keep, np.clip((far - np.minimum(own, 2.5) * .75) / .35 + .2, 0, 1))
    return cv2.GaussianBlur(keep, (0, 0), 3) * float(plan["weight"][i])


def sharpness(plan, normal, faces):
    """How much fine detail every shot's new face needs to be as sharp as the normal pass 2 around it: 0 to 1.2."""
    height, width = normal.shape[1:3]
    k = max(width / plan["width"], height / plan["height"])
    left, top, gains = (width - plan["width"] * k) / 2, (height - plan["height"] * k) / 2, {}

    def fine(picture):
        return picture - cv2.GaussianBlur(picture, (0, 0), 1.3)

    for number, shot in enumerate(plan["shots"], 1):
        values = []
        for i in np.linspace(shot["on"], shot["z"] - 1, 9).astype(int) if shot["face"] else ():
            x, y, s = plan["boxes"][i]
            side = max(8, round(s * k))
            if plan["weight"][i] < 1:
                continue
            old = cv2.warpAffine(normal[i][..., :3], np.float32([[1, 0, x * k + left], [0, 1, y * k + top]]), (side, side),
                                 flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            new = cv2.resize(faces[i][..., :3], (side, side), interpolation=cv2.INTER_AREA)
            face = np.s_[int(side * .28):int(side * .66), int(side * .34):int(side * .66)]
            values.append(fine(old)[face].std() / max(float(fine(new)[face].std()), 1e-5) - 1)
        gains[number] = float(np.clip(np.median(values), 0, 1.2)) if values else 0.0
    return gains
