# Turn your year into a video

Your own photos, turned into a short vertical video with music. Pick a style, download it and follow the guide. By [WPAccess](https://www.instagram.com/wpaccess/).

| Style | What you get | Download |
|---|---|---|
| [Paper collage](#paper-collage) | You and your year, cut out of paper, month by month | [⬇ paper-collage.zip](downloads/paper-collage.zip?raw=true) |
| [Year in numbers](#year-in-numbers) | One big number after another, in bright colours | [⬇ year-in-numbers.zip](downloads/year-in-numbers.zip?raw=true) |
| [Retro game](#retro-game) | You as the player in an old console game, with a boss fight | [⬇ retro-game.zip](downloads/retro-game.zip?raw=true) |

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

## Something went wrong?

Look at the last pages of the guide for your style: [paper collage](styles/paper-collage/guide.pdf), [year in numbers](styles/year-in-numbers/guide.pdf) or [retro game](styles/retro-game/guide.pdf). Still stuck? Open an issue here and paste what the AI told you. Issues are public, so don't add your photos.

## Licence

[MIT](LICENSE): use it and change it, and keep the credit. The paper collage cover picture is a photo of me, so it is not included in that licence. The person finder is Google's MediaPipe Selfie Segmentation model, under its own [Apache 2.0 licence](styles/paper-collage/source/person-finder-LICENSE.txt). The fonts in year in numbers are [Anton](styles/year-in-numbers/source/font-big-LICENSE.txt) and [Archivo Black](styles/year-in-numbers/source/font-small-LICENSE.txt), under the SIL Open Font License. The letters in retro game are drawn by its own program.
