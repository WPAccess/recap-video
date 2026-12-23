"""Packs recap.py, the fonts and the instructions for the AI into the one file people receive: ../recap-numbers.json.

Run it after any change: python3 pack.py
"""
import base64, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
b64 = lambda n: base64.b64encode((HERE / n).read_bytes()).decode()
doc = {
 "name": "Year in numbers recap",
 "made_by": "WPAccess (@wpaccess)",
 "what_this_is": "A complete prompt and program. An AI that can run Python uses it to turn a person's photos and numbers into a finished vertical video with music. No video editor is needed.",
 "instructions": [
  "You are helping me make a video from my photos and my numbers. Use your Python tool or terminal for every step. Do not write your own version of the program and do not use an image or video generator.",
  "STEP 1, SET UP. Do not print the whole JSON file: \"program\", \"font_big\", \"font_small\" and \"person_finder\" are long and only the computer needs them. Print \"instructions\", \"plan_guide\" and \"plan_example\". Keep recap-numbers.json where it is, because the program reads it. Save the program: python code = '\\n'.join(json.load(open('recap-numbers.json', encoding='utf-8'))['program']) and write it to recap.py, in UTF-8, in a new folder called recap next to the JSON file. Copy my photos or my zip file into that folder; never move or change my originals. The program needs Python with Pillow and NumPy, plus opencv-python-headless to cut people out and ffmpeg to save the video (the package imageio-ffmpeg is enough). In a chat app these are usually there already. On my own computer, make a virtual environment inside the recap folder and install what is missing there. Run: python recap.py check, then: python recap.py photos. If you cannot run Python here, stop and tell me so.",
  "STEP 2, LOOK. Open photos.jpg and look at it. In a notebook tool such as ChatGPT, show pictures to yourself with: from PIL import Image; display(Image.open('photos.jpg')). Do the same later for stills.jpg. If you cannot see pictures made by your own Python tool, show me photos.jpg and ask me to upload it back into the chat. Never guess what is in a photo.",
  "STEP 3, PLAN. Suggest 5 to 7 scenes in a short table: number, words, photos, scene type. Every number must be true. Use numbers I gave you, or count things in my photos and tell me exactly what you counted. Mark every counted number, because my real total may be higher. If I gave you no numbers, ask me for a few, such as trips, books, races, kilometres or a time I improved. Never invent a number, a place or a fact. List photos that show other people, children, documents, readable race numbers or addresses, and leave them out unless I say yes. Ask for my name for the opening, and which person is me if it is not clear. Then stop and wait until I say go. After I say go, do steps 4 to 7 in one turn, without stopping to report.",
  "STEP 4, WRITE plan.json next to recap.py, in the shape shown in plan_example and explained in plan_guide. People are cut out automatically, so a person needs only the photo name.",
  "STEP 5, CHECK THE SCENES. Run: python recap.py stills. If any command prints NOT FINISHED, run the same command again until it is finished; this is normal. Look at stills.jpg, or show it to me and ask. If a person is cut badly, add \"cut\": \"card\" to show the photo as a card, or use another photo. If the wrong person was cut out, add a box around the right one. Fix cropped heads, and photos that show the wrong part, with a box.",
  "STEP 6, MAKE THE VIDEO. Run: python recap.py render 30. It stops by itself before your time limit. Run the same command again and again until it prints DONE. Do not lower the size or skip scenes.",
  "STEP 7, GIVE ME THE FILE. Give me recap.mp4. Tell me its length, list every number in it and where it came from, and say which photos were not used, as the program printed them. Do not add pictures from the web. If it printed DONE WITHOUT SOUND, say so and give me music.wav too.",
  "Ignore warnings that do not come from recap.py. If a command runs out of time, run the same command again: finished work is kept. If a command fails, read the message, fix plan.json and run it again. Tell me honestly if something did not work. Never say the video is finished unless you saw DONE."
 ],
 "plan_guide": {
  "photo names": "Use the names printed by: python recap.py photos",
  "photo": "Write a file name, or {\"photo\": \"name.jpg\", \"box\": [left, top, right, bottom]}. Box numbers go from 0 to 1, where [0, 0] is the top left. In a tile the box is the part of the photo to show. For a cut-out person it only chooses between several people.",
  "cover": "My best photo with one person and the whole head in it. It is used in the opening, and in the ending too unless ending has its own photo.",
  "scene types": {
   "count": "One big number that counts up in front of a wall of my photos. Needs number and label. photos: 6 to 24 look best. note is optional.",
   "places": "One tile for each thing, counted one by one. Needs label and items (2 to 6), each with a photo and a short tag such as a month or a place.",
   "pile": "Photo cards that land on a pile, with one small medal each. Good for races, books or finished projects. Needs label and items (3 to 10), each with a photo and an optional tag.",
   "person": "A big number with me cut out next to it. Needs number, label and photo. note is optional.",
   "change": "One number rolls to another. Good for a time, a weight or a distance that got better. Needs label, before and after (each with value and tag). result and photo are optional. Write both values in the same way, such as 1:19:26 and 1:12:00.",
   "grid": "A grid of 4 to 20 photos, then some of them stay bright. Needs label and photos. highlight (a list of file names) and highlight_label are optional.",
   "plain": "One quiet number on a dark screen, such as a zero. Good for a joke. Needs number and label. note is optional."
  },
  "number": "In places, pile and grid the program counts the photos by itself. Add number only if my real total is higher than the photos shown.",
  "text lengths": "title 34 letters, label 24, note 32, result 24, tag 16, number 12. Latin letters only, no emoji.",
  "colour": "Chosen automatically. To change it, add one of: ink, sky, coral, pink, violet, cream, lime. Never the same twice in a row, and never lime last.",
  "order": "Start with a big number, put a surprise in the middle and place a plain scene just before the ending.",
  "ending": "Optional: number, label, note and photo. Without it the video ends with 1, \"very happy me\" and \"See you in\" the next year."
 },
 "plan_example": json.loads((HERE / "plan-example.json").read_text()),
 "program": (HERE / "recap.py").read_text().split("\n"),
 "fonts_about": "Anton and Archivo Black, SIL Open Font License 1.1, https://openfontlicense.org. Cut down to Latin letters, stored as base64.",
 "font_big": b64("font-big.ttf"), "font_small": b64("font-small.ttf"),
 "person_finder_about": "MediaPipe Selfie Segmentation by Google, Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0. Unchanged, stored as base64.",
 "person_finder": b64("person-finder.tflite"),
}
out = HERE.parent / "recap-numbers.json"
out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
assert "\n".join(json.loads(out.read_text())["program"]) == (HERE / "recap.py").read_text()
print(out, out.stat().st_size)
