"""CPU checks for the multi-person face fix and its two workflows. No model files are needed."""
import ast
import json
from pathlib import Path
import sys
import unittest

import numpy as np

PACK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACK))
import h3_face_match_core as match
import h3_face_pass_core as core

PROMPT = """subject_definitions:
<Picture 1> is the character sheet of the woman, about 30, red hair.

detailed_description:
[Shot 1] 00:00.000. A wide shot. She sings in the song from 0.2 s to 1.0 s, <d>[English, singing] one two</d>.

[Shot 2] At 00:02.000, HARD CUT to both. The man says from 2.2 s to 2.8 s, <d>[English] Three, four!</d>. She stands there.
"""
WOMAN, MAN = np.eye(8)[0], np.eye(8)[1]


class Net:
    """Everything in the square is a person."""

    def get_inputs(self):
        return [type("Input", (), {"name": "x"})]

    def run(self, _, feed):
        mask = np.ones((1, 1, 320, 320), np.float32)
        mask[..., :4, :] = 0
        return [mask]


def like(person, amount):
    """A face vector with the given likeness to the person."""
    return person * amount + np.eye(8)[7] * np.sqrt(1 - amount ** 2)


def scene(count=90, cut=46, woman=.6, man=.1):
    """Two people. The man is bigger and clearer. They swap sides at the cut."""
    frames = np.full((count, 176, 320, 3), .2, np.float32)
    frames[cut:] = .7
    found, vectors = [], []
    for i in range(count):
        left, right = (120 + i * .2, 60, 20, 24, .85), (180 - i * .2, 56, 28, 34, .95)
        faces, looks = [left, right], [like(WOMAN, woman), like(WOMAN, man) * .5 + MAN * .85]
        found.append(faces)
        vectors.append([match._unit(vector) for vector in (looks if i < cut else looks[::-1])])
    return frames, found, vectors


class PersonTests(unittest.TestCase):
    def test_the_right_person_is_followed_in_every_shot(self):
        frames, found, vectors = scene()
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64)
        self.assertEqual([(s["a"], s["z"], s["face"], s["sure"]) for s in plan["shots"]], [(0, 46, True, True), (46, 90, True, True)])
        for i, side in ((20, 0), (70, 1)):
            x, _, s = plan["boxes"][i]
            face = found[i][side]
            self.assertLess(abs(x + s / 2 - face[0] - face[2] / 2), 3)
            self.assertEqual(plan["others"][i], [found[i][1 - side]])
        self.assertEqual(match.person_sheet(plan, frames).shape[2], 3)
        self.assertNotIn("CHECK THIS ONE", match.person_list(plan))

    def test_a_large_face_gets_a_warning(self):
        frames, found, vectors = scene()
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64)
        self.assertNotIn("already large", match.person_list(plan))
        plan["shots"][1]["height"] = 323
        self.assertEqual(match.person_list(plan).count("already large"), 1)

    def test_nobody_is_fixed_when_the_person_is_not_there(self):
        frames, found, vectors = scene(woman=.05, man=.05)
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64)
        self.assertFalse(any(shot["face"] for shot in plan["shots"]))
        self.assertIn("not found", match.person_list(plan))

    def test_pick_person(self):
        self.assertEqual(match.parse_picks("2=B, 5 = a+c; 7:none"), {2: "B", 5: "AC", 7: ""})
        for wrong in ("B", "2=", "2=BC"):
            with self.assertRaises(ValueError):
                match.parse_picks(wrong)
        frames, found, vectors = scene()
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64, picks={1: "B", 2: ""})
        x, _, s = plan["boxes"][20]
        self.assertLess(abs(x + s / 2 - found[20][1][0] - 14), 3)
        self.assertFalse(plan["shots"][1]["face"])
        for picks in ({1: "F"}, {9: "A"}):
            with self.assertRaises(ValueError):
                match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], picks=picks)

    def test_a_sure_shot_helps_a_hard_one(self):
        def track(vector, a, z, x=0):
            return {"frames": list(range(a, z)), "faces": [(x, 0, 30, 30, .9)] * (z - a), "vectors": [vector] * (z - a)}

        turned = match._unit(like(WOMAN, .65) + np.eye(8)[3] * .8)
        hard = match._unit(WOMAN * .22 + np.eye(8)[3] * .6 + np.eye(8)[7] * .75)
        shots = [[track(turned, 0, 30), track(MAN, 0, 30, 90)], [track(hard, 30, 60), track(MAN, 30, 60, 90)]]
        self.assertLess(hard @ WOMAN, match.MAYBE)
        result = match.choose(shots, [WOMAN])
        self.assertEqual([item["chain"] for item in result], [[0], [0]])
        self.assertEqual([item["sure"] for item in result], [True, False])

    def test_people_who_cross_keep_their_track(self):
        found = [[(i * 4, 50, 30, 30, .9), (160 - i * 4, 50, 30, 30, .9)] for i in range(41)]
        tracks = match.link(found, [[WOMAN, MAN]] * 41, 0, 41)
        self.assertEqual(sorted(len(track["frames"]) for track in tracks), [41, 41])
        for track in tracks:
            self.assertEqual(len({tuple(vector) for vector in track["vectors"]}), 1)

    def test_a_track_never_goes_over_to_somebody_else(self):
        found = [[(100 + i, 50, 30, 30, .9)] for i in range(40)]
        tracks = match.link(found, [[WOMAN if i < 20 else MAN] for i in range(40)], 0, 40)
        self.assertEqual([(track["frames"][0], track["frames"][-1]) for track in tracks], [(0, 19), (20, 39)])

    def test_long_absence_is_not_pasted_but_a_turned_head_is(self):
        seen = [i for i in range(100) if not 20 <= i < 30 and not 50 <= i < 80]
        weight = match._visible(seen, 0, 100)
        self.assertTrue((weight[20:30] == 1).all())
        self.assertTrue((weight[50:80] == 0).all())
        self.assertTrue(0 < weight[49] < 1 and 0 < weight[80] < 1)

    def test_other_faces_stay_untouched(self):
        frames, found, vectors = scene()
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64)
        squares = np.ones((90, 64, 64, 3), np.float32) * .9
        out, plain = frames.copy(), frames.copy()
        core.paste_faces(plan, frames, squares, Net(), out, keep=match.keep_person, sharpen=match.sharpness(plan, frames, squares))
        core.paste_faces(plan, frames, squares, Net(), plain)
        i = 40                                                  # the two heads are close together here
        (x, y, w, h), (ox, oy, ow, oh) = (tuple(map(int, face[:4])) for face in found[i])
        hers, his = np.s_[i, y + 4:y + h - 4, x + 4:x + w - 4], np.s_[i, oy + 8:oy + oh - 8, ox + 8:ox + ow - 8]
        self.assertGreater(np.abs(out[hers] - frames[hers]).min(), .02)
        self.assertLess(np.abs(out[his] - frames[his]).max(), .01)
        self.assertGreater(np.abs(plain[his] - frames[his]).max(), .02)

    def test_prompt_gives_no_line_of_somebody_else(self):
        frames, found, vectors = scene()
        plan = match.make_person_plan(frames, PROMPT, found, vectors, [WOMAN], size=64)
        self.assertIn("Three", match.person_prompt(plan, PROMPT, "woman"))
        text = match.person_prompt(plan, PROMPT, "woman", others_say="three four")
        self.assertIn("one two", text)
        self.assertNotIn("Three", text)
        self.assertNotIn("She speaks", text)
        self.assertNotIn("alone", text)
        self.assertNotIn("only person", match.person_prompt(plan, "a woman sings", "woman"))
        with self.assertRaises(ValueError):
            match.person_prompt(plan, PROMPT, "woman", others_say="five")


class WorkflowTests(unittest.TestCase):
    def load(self, name):
        folder = PACK / "workflows"
        return [json.loads((folder / f"VRGDG_H3_2Pass_FaceFix_{name}{end}.json").read_text(encoding="utf-8")) for end in ("", "_API")]

    def test_links_nodes_and_no_private_paths(self):
        source = (PACK / "VRGDG_H3FaceMatchNodes.py").read_text(encoding="utf-8")
        inputs = {}
        for item in ast.parse(source).body:
            if isinstance(item, ast.ClassDef):
                returned = next(node for node in ast.walk(item) if isinstance(node, ast.Return))
                inputs[item.name] = [key.value for part in returned.value.values for key in part.keys]
        for name in ("HQ_MultiPerson", "LowVRAM_MultiPerson"):
            canvas, api = self.load(name)
            nodes = {node["id"]: node for node in canvas["nodes"]}
            self.assertEqual(len({link[0] for link in canvas["links"]}), len(canvas["links"]))
            for link, start, output, target, slot, kind in canvas["links"]:
                self.assertIn(link, nodes[start]["outputs"][output]["links"])
                self.assertEqual(nodes[target]["inputs"][slot]["link"], link)
                self.assertIn(kind, (nodes[start]["outputs"][output]["type"], nodes[target]["inputs"][slot]["type"]))
            new = {key: node for key, node in api.items() if "FaceMatch" in node["class_type"]}
            self.assertEqual(sorted(new), ["82", "83", "90"])
            for key, node in new.items():
                self.assertEqual(sorted(node["inputs"]), sorted(inputs[node["class_type"]]))
                self.assertEqual(nodes[int(key)]["type"], node["class_type"])
                self.assertEqual([item["name"] for item in nodes[int(key)]["inputs"] if item["name"] not in inputs[node["class_type"]]], [])
                linked = {item["name"] for item in nodes[int(key)]["inputs"]}
                values = [node["inputs"][item] for item in inputs[node["class_type"]] if item not in linked or item == "person"]
                self.assertEqual(len(nodes[int(key)]["widgets_values"]), len(values))
            text = json.dumps([canvas, api])
            self.assertNotIn("Users", text)
            self.assertNotIn(":\\\\", text)

    def test_same_settings_as_the_one_person_workflows(self):
        for name in ("HQ", "LowVRAM"):
            one, many = self.load(name)[1], self.load(name + "_MultiPerson")[1]
            self.assertNotIn("FaceMatch", json.dumps(one))
            for key in one:
                if key not in ("12", "20", "60", "71", "79", "82", "83", "90", "91"):
                    self.assertEqual(one[key]["inputs"], many[key]["inputs"], key)


if __name__ == "__main__":
    unittest.main()
