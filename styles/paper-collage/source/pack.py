"""Packs recap.py and the instructions for the AI into the one file people receive: ../recap-free.json.

Run it after any change to recap.py: python3 pack.py
"""
import base64, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
doc = {
 "name": "Paper-collage year recap, free version",
 "made_by": "WPAccess (@wpaccess)",
 "what_this_is": "A complete prompt and program. An AI chat app that can run Python uses it to turn a person's photos into a finished vertical video with music. No video editor is needed.",
 "instructions": [
  "You are helping me make a video from my photos. Use your Python tool for every step. Everything works offline. Do not write your own version of the program and do not use an image or video generator.",
  "STEP 1, SET UP. Do not print the whole JSON file: \"program\" and \"person_finder\" are long and only the computer needs them. Print \"instructions\", \"plan_guide\" and \"plan_example\". Keep recap-free.json where it is, because the program reads the person finder from it. Save the program: python code = '\\n'.join(json.load(open('recap-free.json'))['program']) and write it to recap.py in a new folder called recap. Copy my photos or my zip file into that folder. Run: python recap.py check, then: python recap.py photos. If you cannot run Python in this chat, stop and tell me so.",
  "STEP 2, LOOK. Open photos.jpg and look at it. In a notebook tool such as ChatGPT, show pictures to yourself with: from PIL import Image; display(Image.open('photos.jpg')). Do the same later for cutouts.jpg and stills.jpg. If you cannot see pictures made by your own Python tool, show me photos.jpg and ask me to upload it back into the chat. Never guess what is in a photo.",
  "STEP 3, PLAN. Tell me in a short table: month, photos, layout, paper colour, caption. Use my months only and leave out months with no photos. Do not invent facts, places or numbers about me. List photos that show other people, children, documents, readable race numbers or addresses, and leave them out unless I say yes. Ask which person is me if it is not clear. Then stop and wait until I say go. After I say go, do steps 4 to 8 in one turn, without stopping to report.",
  "STEP 4, WRITE plan.json next to recap.py, in the shape shown in plan_example and explained in plan_guide. People are found and cut out automatically, so a person needs only the photo name. Do not write outlines for people.",
  "STEP 5, CHECK THE CUT-OUTS. Run: python recap.py cutouts. If any command prints NOT FINISHED, run the same command again until it is finished; this is normal. Look at cutouts.jpg, or show it to me and ask. If a person is cut badly, add \"cut\": \"print\" to use a torn photo print instead. If the wrong person was cut out, add a box around the right one.",
  "STEP 6, CHECK THE SCENES. Run: python recap.py stills. Look at stills.jpg, or show it to me and ask. Fix covered faces and anything that looks empty.",
  "STEP 7, MAKE THE VIDEO. Run: python recap.py render 30. It stops by itself before your time limit. Run the same command again and again until it prints DONE. Do not lower the size or skip scenes.",
  "STEP 8, GIVE ME THE FILE. Give me a download link for recap.mp4. Tell me its length, and which photos were used and not used, exactly as the program printed them. Do not add pictures from the web. If it printed DONE WITHOUT SOUND, say so and give me music.wav too.",
  "Ignore warnings that do not come from recap.py. If a command runs out of time, run the same command again: finished work is kept. If a command fails, read the message, fix plan.json and run it again. Tell me honestly if something did not work. Never say the video is finished unless you saw DONE."
 ],
 "plan_guide": {
  "photo names": "Use the names printed by: python recap.py photos",
  "positions": "All numbers go from 0 to 1. [0, 0] is the top left of the photo and [1, 1] is the bottom right. A box is [left, top, right, bottom]. An outline is a list of [x, y] points around the subject.",
  "cover": "My best portrait. It is used in the opening.",
  "colour": ["orange", "blue", "mustard", "red", "purple", "teal", "pink", "green"],
  "colour rule": "Never the same colour twice in a row.",
  "caption": "At most 28 letters. Friendly and true.",
  "layout": {
   "hero": "One big person in front of a sunburst. Up to 2 extras. The safe choice.",
   "mountain": "A person in front of a landscape. Needs background: the file name of a landscape. The sky is removed automatically.",
   "barbell": "A person with a barbell. Needs 1 or 2 extras, which become the weights. Good for food or medals.",
   "orbit": "A person with up to 6 small things around them.",
   "poster": "A person jumping out of a paper poster. Good for full-body photos. Up to 2 extras.",
   "plate": "Food or an object is the star, shown as a clean circle. Needs a box. Up to 3 extras. Do not use it for photos of me."
  },
  "layout rule": "Use different layouts, and choose the one that fits the photos.",
  "main, extra and cover fields": {
   "photo": "file name",
   "kind": "person (default, printed black and white), object (cut out, in colour) or round (a clean circle around a plate, bowl or medal; needs only a box)",
   "outline": "only for kind = object: 15 to 30 points around it",
   "box": "for round: a box around the plate or bowl. For a person: only needed when there are several people, a rough box around the right one. For cut = print: the part of the photo to show",
   "inside": "optional list of boxes that are surely part of the subject, if a piece is missing",
   "outside": "optional list of boxes that are surely background, if some is stuck on",
   "cut": "print = use a torn photo print instead of a cut-out"
  },
  "already cut out": "A PNG with a transparent background is used as it is and needs no outline."
 },
 "plan_example": {
  "year": 2026, "cover": {"photo": "June_me.jpg"}, "cover_colour": "mustard", "ending": "SEE YOU NEXT YEAR", "ending_colour": "green",
  "scenes": [
   {"month": "JANUARY", "caption": "cold nose, big mountain", "colour": "blue", "layout": "mountain", "main": {"photo": "January_me.jpg"}, "background": "January_peak.jpg"},
   {"month": "FEBRUARY", "caption": "dumplings won", "colour": "pink", "layout": "plate", "main": {"photo": "February_plate.jpg", "kind": "round", "box": [0.1, 0.3, 0.9, 0.8]}},
   {"month": "APRIL", "caption": "lifting plates", "colour": "orange", "layout": "barbell", "main": {"photo": "April_gym.jpg"},
    "extra": [{"photo": "April_lunch.jpg", "kind": "round", "box": [0.2, 0.3, 0.8, 0.7]}]},
   {"month": "JUNE", "caption": "slow coffee", "colour": "teal", "layout": "hero", "main": {"photo": "June_me.jpg"},
    "extra": [{"photo": "June_fries.jpg", "kind": "round", "box": [0.4, 0.3, 0.7, 0.9]}]}
  ]
 },
 "program": (HERE / "recap.py").read_text().split("\n"),
 "person_finder_about": "MediaPipe Selfie Segmentation by Google, Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0. Unchanged, stored as base64.",
 "person_finder": base64.b64encode((HERE / "person-finder.tflite").read_bytes()).decode(),
}
out = HERE.parent / "recap-free.json"
out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
assert "\n".join(json.loads(out.read_text())["program"]) == (HERE / "recap.py").read_text()
print(out, out.stat().st_size)
