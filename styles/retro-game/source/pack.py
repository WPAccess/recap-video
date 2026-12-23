"""Packs recap.py and the instructions for the AI into the one file people receive: ../recap-game.json.

Run it after any change: python3 pack.py
"""
import base64, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
doc = {
 "name": "Retro game recap",
 "made_by": "WPAccess (@wpaccess)",
 "what_this_is": "A complete prompt and program. An AI that can run Python uses it to turn a person's photos into a finished vertical video that looks like an old console game, with music. The person watches the video; it is not a game to play. No video editor is needed.",
 "instructions": [
  "You are helping me make a video from my photos. It looks like an old console game with me as the player. Use your Python tool or terminal for every step. Do not write your own version of the program and do not use an image or video generator.",
  "STEP 1, SET UP. Do not print the whole JSON file: \"program\" and \"person_finder\" are long and only the computer needs them. Print \"instructions\", \"plan_guide\" and \"plan_example\". Keep recap-game.json where it is, because the program reads it. Save the program: python code = '\\n'.join(json.load(open('recap-game.json', encoding='utf-8'))['program']) and write it to recap.py, in UTF-8, in a new folder called recap next to the JSON file. Copy my photos or my zip file into that folder; never move or change my originals. The program needs Python with Pillow and NumPy, plus opencv-python-headless to cut people out and ffmpeg to save the video (the package imageio-ffmpeg is enough). In a chat app these are usually there already. On my own computer, make a virtual environment inside the recap folder and install what is missing there. Run: python recap.py check, then: python recap.py photos. If you cannot run Python here, stop and tell me so.",
  "STEP 2, LOOK. Open photos.jpg and look at it. In a notebook tool such as ChatGPT, show pictures to yourself with: from PIL import Image; display(Image.open('photos.jpg')). Do the same later for stills.jpg. If you cannot see pictures made by your own Python tool, show me photos.jpg and ask me to upload it back into the chat. Never guess what is in a photo.",
  "STEP 3, PLAN. Suggest 4 or 5 levels in a short table: level, what happens, words on screen, photos. Make it funny and about me: a small thing I had to beat this year, such as my alarm clock or my inbox, makes a better boss than something big. Numbers, dates and places must be true. Use what I gave you, or count things in my photos and tell me exactly what you counted, because my real total may be higher. Jokes are welcome, but nobody should be able to take a joke for a fact. List photos that show other people, children, documents, readable race numbers or addresses, and leave them out unless I say yes. Ask for my name, and which person is me if it is not clear. Then stop and wait until I say go. After I say go, do steps 4 to 7 in one turn, without stopping to report.",
  "STEP 4, WRITE plan.json next to recap.py, in the shape shown in plan_example and explained in plan_guide. People are cut out automatically, so a person needs only the photo name.",
  "STEP 5, CHECK THE LEVELS. Run: python recap.py stills. If any command prints NOT FINISHED, run the same command again until it is finished; this is normal. Look at stills.jpg, or show it to me and ask. If a person is cut badly, use another photo, or add \"cut\": \"card\" to show the photo as a card. If the wrong person was cut out, add a box around the right one. If a photo shows the wrong part, add a box.",
  "STEP 6, MAKE THE VIDEO. Run: python recap.py render 30. It stops by itself before your time limit. Run the same command again until it prints DONE. Do not skip levels.",
  "STEP 7, GIVE ME THE FILE. Give me recap.mp4. Tell me its length, list every number, date and place in it and where it came from, and say which photos were not used, as the program printed them. Do not add pictures from the web. If it printed DONE WITHOUT SOUND, say so and give me music.wav too.",
  "Ignore warnings that do not come from recap.py. If a command runs out of time, run the same command again: finished work is kept. If a command fails, read the message, fix plan.json and run it again. Tell me honestly if something did not work. Never say the video is finished unless you saw DONE."
 ],
 "plan_guide": {
  "photo names": "Use the names printed by: python recap.py photos",
  "photo": "Write a file name, or {\"photo\": \"name.jpg\", \"box\": [left, top, right, bottom]}. Box numbers go from 0 to 1, where [0, 0] is the top left. For a picture the box is the part to show, so use it to get close to the subject: small details disappear in pixel art. For a cut-out person it only chooses between several people.",
  "name": "The player's name, at most 14 letters.",
  "cover": "The player: one person, whole head visible, clear of the background. From head to feet is best. If the photo stops at the waist or chest, the program draws little legs. It is used in every level, unless the level has its own photo.",
  "title": "Optional. The word above the name in the opening. Without it: SUPER.",
  "scene types": {
   "run": "I run, jump over three things and pick up seven. Needs text, such as \"Jump over the sofa\". obstacle: sofa, alarm, laptop, cactus or rain. collect: medal, star, heart, coin, book or note. place: day, night, snow, desert or city. signs: up to 5 photos on boards I run past, each with an optional short tag such as a month.",
   "catch": "Photos fly to me and get counted. Good for food. Needs text and photos (3 to 12). word is what is counted: YUM, unless you choose another. Use a photo of me from the waist up.",
   "boss": "I fight one thing in three moves. boss is \"dumpling\" (a drawn one) or a photo with the subject in the middle; it gets an angry face. Never use a photo of a person. Needs name, line (what the screen says when it arrives), moves (exactly 3 short ones) and win (the joke after I win).",
   "trophies": "I stand under a row of prizes that are counted one by one. Needs label and number (1 to 12, and true). icon: medal, star, heart, coin, book or note.",
   "map": "I walk along a path from stop to stop, and each stop shows its photo. Good for trips. Needs text and items (2 to 6), each with a photo and a tag such as a place."
  },
  "photo in a level": "Every level can have its own photo of me, as \"photo\".",
  "text lengths": "text 28 letters, label 24, tag 11 on signs and 14 on a map, boss name 14, line 26, each move 14, win 40, word 8, ending note 24. Everything becomes capital letters. Letters from Western and Central European languages work. No emoji.",
  "order": "Start with run, put the boss in the middle and trophies or map near the end. Do not use the same type twice in a row. Four or five levels make 35 to 50 seconds.",
  "score": "The score at the top is only decoration. Do not describe it as a real number.",
  "ending": "Optional: text, stats, note and photo. stats has up to 4 lines, each [word, value], at most 18 letters together. They must be true, or clearly a joke such as [\"SALADS\", \"???\"]. Without a note it says \"See you in\" the next year."
 },
 "plan_example": json.loads((HERE / "plan-example.json").read_text()),
 "program": (HERE / "recap.py").read_text().split("\n"),
 "person_finder_about": "MediaPipe Selfie Segmentation by Google, Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0. Unchanged, stored as base64.",
 "person_finder": base64.b64encode((HERE / "person-finder.tflite").read_bytes()).decode(),
}
out = HERE.parent / "recap-game.json"
out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
assert "\n".join(json.loads(out.read_text())["program"]) == (HERE / "recap.py").read_text()
print(out, out.stat().st_size)
