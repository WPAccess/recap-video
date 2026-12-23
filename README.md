# Turn your year into a video

Your own photos, turned into a short vertical video with music. Pick a style, download it and follow the guide. By [WPAccess](https://www.instagram.com/wpaccess/).

| Style | What you get | Download |
|---|---|---|
| [Paper collage](#paper-collage) | You and your year, cut out of paper, month by month | [⬇ paper-collage.zip](downloads/paper-collage.zip?raw=true) |
| [Year in numbers](#year-in-numbers) | One big number after another, in bright colours | [⬇ year-in-numbers.zip](downloads/year-in-numbers.zip?raw=true) |
| [Retro game](#retro-game) | You as the player in an old console game, with a boss fight | [⬇ retro-game.zip](downloads/retro-game.zip?raw=true) |
| [Film scrapbook](#film-scrapbook) | Instant photos taped down and written on, page by page | [⬇ scrapbook.zip](downloads/scrapbook.zip?raw=true) |
| [Newspaper](#newspaper) | A front page about you for every chapter, with headlines and red stamps | [⬇ newspaper.zip](downloads/newspaper.zip?raw=true) |
| [Travel map](#travel-map) | A dotted trail across a drawn map, with your photos at every stop | [⬇ travel-map.zip](downloads/travel-map.zip?raw=true) |
| [Magazine covers](#magazine-covers) | A new glossy cover for every chapter, with you in front of the title | [⬇ magazine.zip](downloads/magazine.zip?raw=true) |
| [Movie trailer](#movie-trailer) | Serious title cards, slow shots and your name in gold | [⬇ movie-trailer.zip](downloads/movie-trailer.zip?raw=true) |
| [Camcorder tape](#camcorder-tape) | An old home tape with shaky hands, zooms, date stamps and a rewind | [⬇ camcorder.zip](downloads/camcorder.zip?raw=true) |
| [Passport stamps](#passport-stamps) | A made-up travel book with tickets that tear and ink stamps | [⬇ passport.zip](downloads/passport.zip?raw=true) |
| [Comic book](#comic-book) | You as the hero, with panels, speech bubbles and POW bursts | [⬇ comic-book.zip](downloads/comic-book.zip?raw=true) |

Unzip the file and open **guide.pdf** first. It takes you through every step.

**Your photos:** every way sends your photos to an AI company. Free apps may use what you upload to train their AI, so check the data settings first. Leave out anything private.

## Paper collage

<img src="media/cover.jpg" width="280" alt="A January scene from the video: a person in ski goggles, cut out of paper, in front of a paper mountain">

| | Way 1: Claude Code | Way 2: free tools |
|---|---|---|
| **You need** | A Mac and a paid Claude plan | A free AI chat app that can run Python |
| **You get** | A finished video with music. Every piece of paper moves | A finished video with music. Simpler scenes and fewer moving pieces |
| **You use** | [way-1-prompt.txt](styles/paper-collage/way-1-prompt.txt) | [recap-free.json](styles/paper-collage/recap-free.json) and [way-2-message.txt](styles/paper-collage/way-2-message.txt) |

### Way 2 in short

1. Put 6 to 12 photos in one zip file, with the month in each file name, such as `january-1.jpg`.
2. Sign in to ChatGPT. It won't take files without an account.
3. Attach `recap-free.json` and your zip file, then paste the text from `way-2-message.txt`.
4. If it asks for `photos.jpg`, download that file from the chat and send it back.
5. Check the plan, then say "go".

**What I tested:** Way 1 on one Mac. Way 2 on ChatGPT Go, where the last two tests took 4 to 6 minutes. I have not tested the ChatGPT Free plan or the Claude app. On a free plan you may hit a limit and have to carry on later.

## Year in numbers

<img src="media/year-in-numbers.jpg" width="560" alt="Three scenes from the sample video: a drawn person jumping under 2026, the number 214 over a wall of pictures, and the number 6 next to a pile of books">

The person and pictures in this sample are made up.

1. Write down three to six true numbers from your year, such as trips, books or races.
2. Choose 10 to 25 photos. For a chat app, put them in one zip file. For Claude Code, put them in a folder called `photos` next to `recap-numbers.json`.
3. Give the AI [recap-numbers.json](styles/year-in-numbers/recap-numbers.json) and your photos.
4. Send the text from [start-message.txt](styles/year-in-numbers/start-message.txt), with your name and numbers filled in.
5. Check the plan, then say "go".

You need Claude Code, or a chat app that can run Python and handle files. The same program makes the video in both.

**What I tested:** the program on one Mac, with sample pictures and with real photos. I have not tested this style in ChatGPT or another chat app yet.

## Retro game

<img src="media/retro-game.jpg" width="560" alt="Three scenes from the sample video: a drawn person running past travel pictures, a fight with an angry pizza, and six books collected as prizes">

The person and pictures in this sample are made up. You get a video to watch and share, not a game to play.

1. Think of four or five levels, such as a run past your trips, a food level and a boss. The boss can be anything small you had to beat, such as your inbox.
2. Choose 8 to 25 photos, with at least one of just you from head to feet. For a chat app, put them in one zip file. For Claude Code, put them in a folder called `photos` next to `recap-game.json`.
3. Give the AI [recap-game.json](styles/retro-game/recap-game.json) and your photos.
4. Send the text from [start-message.txt](styles/retro-game/start-message.txt), with the lines at the end filled in.
5. Check the plan, then say "go".

You need Claude Code, or a chat app that can run Python and handle files. The same program makes the video in both.

**What I tested:** the program on one Mac, with sample pictures and with real photos. I have not tested this style in ChatGPT or another chat app yet.

## How to use the styles below

Paper collage, year in numbers and retro game have their own steps above. The other eight all work the same way:

1. Think about your year. Dates, places and numbers must be true.
2. Choose your photos, including one of just you. For a chat app, put them in one zip file. For Claude Code, put them in a folder called `photos` next to the style's JSON file.
3. Give the AI the JSON file and your photos.
4. Send the text from the style's `start-message.txt`, with the lines at the end filled in.
5. Check the plan, then say "go".

You need Claude Code, or a chat app that can run Python and handle files. You get a 30 second vertical video with music. The people and pictures in every sample are made up.

**What I tested:** the eight styles below on one Mac, with made-up sample pictures. I have not tested them in ChatGPT or another chat app yet.

## Film scrapbook

<img src="media/scrapbook.jpg" width="560" alt="Three scenes from the sample video: a title card with a jumping drawn person, photos of a mountain and a pizza taped to a dark page, and a note saying What a year">

Instant photos drop onto a page, develop, get taped down and get a short note. All of them pile up at the end.

Files: [recap-scrapbook.json](styles/scrapbook/recap-scrapbook.json), [start-message.txt](styles/scrapbook/start-message.txt) and [guide.pdf](styles/scrapbook/guide.pdf).

## Newspaper

<img src="media/newspaper.jpg" width="560" alt="Three scenes from the sample video: front pages with the headlines about a year, a cold hill and finished books">

Each chapter of your year becomes a front page with a headline, dot-printed photos, a short story and a stamp.

Files: [recap-newspaper.json](styles/newspaper/recap-newspaper.json), [start-message.txt](styles/newspaper/start-message.txt) and [guide.pdf](styles/newspaper/guide.pdf).

## Travel map

<img src="media/travel-map.jpg" width="560" alt="Three scenes from the sample video: a drawn map with a small person, a stop called Night City with photos, and the whole trail at the end">

You are cut out and walk a drawn map along a dotted trail. At every stop your photos pop up with a name sign.

Files: [recap-travel-map.json](styles/travel-map/recap-travel-map.json), [start-message.txt](styles/travel-map/start-message.txt) and [guide.pdf](styles/travel-map/guide.pdf).

## Magazine covers

<img src="media/magazine.jpg" width="560" alt="Three scenes from the sample video: covers titled Maya with a smiling drawn person, a pizza issue and a person of the year">

Every chapter becomes a magazine cover with your name as the masthead. Photos of just you are cut out and stand in front of it.

Files: [recap-magazine.json](styles/magazine/recap-magazine.json), [start-message.txt](styles/magazine/start-message.txt) and [guide.pdf](styles/magazine/guide.pdf).

## Movie trailer

<img src="media/movie-trailer.jpg" width="560" alt="Three scenes from the sample video: the words One Person in gold, a pizza with the caption Pizza, and Maya 2026 in gold">

Gold words on black, one short scene after each, and your name at the end. Read in order, the cards make one dramatic sentence.

Files: [recap-movie-trailer.json](styles/movie-trailer/recap-movie-trailer.json), [start-message.txt](styles/movie-trailer/start-message.txt) and [guide.pdf](styles/movie-trailer/guide.pdf).

## Camcorder tape

<img src="media/camcorder.jpg" width="560" alt="Three scenes from the sample video: a blue tape start screen, a zoom on a pizza with a message, and a stop screen">

Your photos play like clips from an old home video, with a red REC dot, a clock, a message and a rewind at the end.

Files: [recap-camcorder.json](styles/camcorder/recap-camcorder.json), [start-message.txt](styles/camcorder/start-message.txt) and [guide.pdf](styles/camcorder/guide.pdf).

## Passport stamps

<img src="media/passport.jpg" width="560" alt="Three scenes from the sample video: a red travel book, a ticket from Desk to Beach with stamps, and a page of photos saying See you in 2027">

A made-up travel book opens on you. Each trip gets two photos, a ticket that tears and two stamps.

Files: [recap-passport.json](styles/passport/recap-passport.json), [start-message.txt](styles/passport/start-message.txt) and [guide.pdf](styles/passport/guide.pdf).

## Comic book

<img src="media/comic-book.jpg" width="560" alt="Three scenes from the sample video: a comic cover, a page of pizza panels and The End with a burst">

A comic cover with you cut out, then pages of panels that slam in with captions, bubbles and sound words.

Files: [recap-comic-book.json](styles/comic-book/recap-comic-book.json), [start-message.txt](styles/comic-book/start-message.txt) and [guide.pdf](styles/comic-book/guide.pdf).

## Something went wrong?

Look at the last pages of the guide for your style: [paper collage](styles/paper-collage/guide.pdf), [year in numbers](styles/year-in-numbers/guide.pdf), [retro game](styles/retro-game/guide.pdf), or the guide inside any other style's folder. Still stuck? Open an issue here and paste what the AI told you. Issues are public, so don't add your photos.

## Licence

[MIT](LICENSE): use it and change it, and keep the credit. The paper collage cover picture is a photo of me, so it is not included in that licence. The person finder is Google's MediaPipe Selfie Segmentation model, under its own [Apache 2.0 licence](styles/paper-collage/source/person-finder-LICENSE.txt). The fonts in year in numbers are [Anton](styles/year-in-numbers/source/font-big-LICENSE.txt) and [Archivo Black](styles/year-in-numbers/source/font-small-LICENSE.txt), under the SIL Open Font License. The letters in retro game are drawn by its own program. The other eight styles use Anton and Archivo Black (SIL Open Font License), DejaVu fonts (DejaVu Fonts licence) and, in newspaper, a cut-down and renamed KaTeX Fraktur (SIL Open Font License). The licence files are in [shared/fonts](shared/fonts). Their code is MIT too: the common part is in [shared/core.py](shared/core.py) and each style is in [shared/styles](shared/styles).
