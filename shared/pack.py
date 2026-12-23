"""Packs the shared base, one style and the instructions for the AI into the one file people receive.

  python3 shared/pack.py            every style        python3 shared/pack.py comic-book
"""
import base64, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
INFO = json.loads((HERE / "info.json").read_text())


def instructions(style, i):
    return [
        f"You are helping me make a video from my photos, in this style: {i['look']} Use your Python tool or terminal for every step. Do not write your own version of the program and do not use an image or video generator.",
        f"STEP 1, SET UP. Do not print the whole JSON file: \"program\", \"fonts\" and \"person_finder\" are long and only the computer needs them. Print \"instructions\", \"plan_guide\" and \"plan_example\". Keep recap-{style}.json where it is, because the program reads it. Save the program: python code = '\\n'.join(json.load(open('recap-{style}.json', encoding='utf-8'))['program']) and write it to recap.py, in UTF-8, in a new folder called recap next to the JSON file. Copy my photos or my zip file into that folder; never move or change my originals. The program needs Python with Pillow and NumPy, plus opencv-python-headless to cut people out and ffmpeg to save the video (the package imageio-ffmpeg is enough). In a chat app these are usually there already. On my own computer, make a virtual environment inside the recap folder and install what is missing there. Run: python recap.py check, then: python recap.py photos. If you cannot run Python here, stop and tell me so.",
        "STEP 2, LOOK. Open photos.jpg and look at it. In a notebook tool such as ChatGPT, show pictures to yourself with: from PIL import Image; display(Image.open('photos.jpg')). Do the same later for stills.jpg. If you cannot see pictures made by your own Python tool, show me photos.jpg and ask me to upload it back into the chat. Never guess what is in a photo.",
        f"STEP 3, PLAN. Suggest the {i['unit']} in a short table with their words and photos. Make it funny and about me, but dates, places and numbers must be true: use what I gave you, or count things in my photos and tell me exactly what you counted. Jokes are welcome, but nobody should be able to take a joke for a fact. List photos that show other people, children, documents, readable race numbers or addresses, and leave them out unless I say yes. Ask for my name, and which person is me if it is not clear. Then stop and wait until I say go. After I say go, do steps 4 to 7 in one turn, without stopping to report.",
        "STEP 4, WRITE plan.json next to recap.py, in the shape shown in plan_example and explained in plan_guide. Do not keep any words or names from plan_example.",
        "STEP 5, CHECK IT. Run: python recap.py stills. If any command prints NOT FINISHED, run the same command again until it is finished; this is normal. Look at stills.jpg, or show it to me and ask. If a photo shows the wrong part, add a box. If a person is cut badly, use another photo, or add \"cut\": \"card\". Shorten any words that look too small.",
        "STEP 6, MAKE THE VIDEO. Run: python recap.py render 30. It stops by itself before your time limit. Run the same command again until it prints DONE. Do not skip parts.",
        "STEP 7, GIVE ME THE FILE. Give me recap.mp4. Tell me its length, list every date, place and number in it and where it came from, and say which photos were not used, as the program printed them. Do not add pictures from the web. If it printed DONE WITHOUT SOUND, say so and give me music.wav too.",
        "Ignore warnings that do not come from recap.py. If a command runs out of time, run the same command again: finished work is kept. If a command fails, read the message, fix plan.json and run it again. Tell me honestly if something did not work. Never say the video is finished unless you saw DONE.",
    ]


def program(style):
    return (HERE / "core.py").read_text() + "\n\n" + (HERE / "styles" / f"{style}.py").read_text() + "\n\nif __name__ == \"__main__\":\n    main()\n"


def pack(style):
    i = INFO[style]; out_dir = ROOT / "styles" / style; (out_dir / "source").mkdir(parents=True, exist_ok=True)
    fonts = ["big", "bold", "serif", "book", "italic", "mono"] + (["fraktur"] if style == "newspaper" else [])
    example = json.loads((HERE / "examples" / f"{style}.json").read_text())
    guide = {"photo names": "Use the names printed by: python recap.py photos",
             "photo": "Write a file name, or {\"photo\": \"name.jpg\", \"box\": [left, top, right, bottom]}. Box numbers go from 0 to 1, where [0, 0] is the top left. The box is the part of the photo to show. For a cut-out person it only chooses between several people.",
             "name": "At most 14 letters.", "cover": "The best photo of just me, whole head visible.", "length": "The video is always 30 seconds.",
             "letters": "Western and Central European letters work. No emoji.", **i["guide"]}
    doc = {"name": i["title"], "made_by": "WPAccess (@wpaccess)",
           "what_this_is": "A complete prompt and program. An AI that can run Python uses it to turn a person's photos into a finished vertical video with music. No video editor is needed.",
           "instructions": instructions(style, i), "plan_guide": guide, "plan_example": example, "program": program(style).split("\n"),
           "fonts_about": "Anton, Archivo Black and Recap Blackletter (a cut-down KaTeX Fraktur): SIL Open Font License 1.1. DejaVu: DejaVu Fonts licence. All cut down to Latin letters, stored as base64.",
           "fonts": {f: b64(HERE / "fonts" / f"{f}.ttf") for f in fonts},
           "person_finder_about": "MediaPipe Selfie Segmentation by Google, Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0. Unchanged, stored as base64.",
           "person_finder": b64(ROOT / "styles/retro-game/source/person-finder.tflite")}
    path = out_dir / f"recap-{style}.json"; path.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    (out_dir / "start-message.txt").write_text(f"Open recap-{style}.json with Python, read its \"instructions\" and follow them exactly. My photos are attached, or in the folder \"photos\" next to that file. Start with step 1. The video must be made by running the program inside the JSON file, not by an image or video generator.\n\nMy name: \nThings I did this year (only true ones): \n")
    lic = [HERE / "fonts" / n for n in ("Anton-LICENSE.txt", "ArchivoBlack-LICENSE.txt", "DejaVu-LICENSE.txt")] + ([HERE / "fonts/Blackletter-LICENSE.txt"] if style == "newspaper" else [])
    for p in lic + [ROOT / "styles/retro-game/source/person-finder-LICENSE.txt"]: (out_dir / "source" / p.name).write_bytes(p.read_bytes())
    assert "\n".join(json.loads(path.read_text())["program"]) == program(style)
    print(path.name, path.stat().st_size)


for s in sys.argv[1:] or INFO: pack(s)
