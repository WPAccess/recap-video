# Turn your year into a paper collage video

Your own photos, cut out and printed on paper, with music. By [WPAccess](https://www.instagram.com/wpaccess/).

<img src="media/cover.jpg" width="280" alt="A January scene from the video: a person in ski goggles, cut out of paper, in front of a paper mountain">

## [⬇ Download everything (one zip)](downloads/paper-collage.zip?raw=true)

Unzip it and open **guide.pdf** first. It takes you through every step.

## Pick your way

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

**Your photos:** both ways send your photos to an AI company. Free apps may use what you upload to train their AI, so check the data settings first. Leave out anything private.

## Something went wrong?

Look at the last two pages of the [guide](styles/paper-collage/guide.pdf). Still stuck? Open an issue here and paste what the AI told you. Issues are public, so don't add your photos.

## Styles

| Style | Folder |
|---|---|
| Paper collage | [styles/paper-collage](styles/paper-collage) |

## Licence

[MIT](LICENSE): use it and change it, and keep the credit. The cover picture is a photo of me, so it is not included in that licence. The person finder in Way 2 is Google's MediaPipe Selfie Segmentation model, under its own [Apache 2.0 licence](styles/paper-collage/source/person-finder-LICENSE.txt).
