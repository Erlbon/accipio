# Video sites

Accipio downloads from YouTube and many other video sites. It uses the free program yt-dlp for this, and yt-dlp comes with Accipio.

To download a video, paste its link in the bar at the top. You can also use the extension's button on the page.

Choose the quality under **Settings > Video sites**: **Best**, **Up to 1080p**, **Up to 720p** or **Audio only (mp3)**.

## Get full quality with ffmpeg

Most large video sites send the picture and the sound as two files. The free program ffmpeg joins them. Accipio does not include ffmpeg.

Without ffmpeg, you get the best single file that the site has. This is often a lower quality. **Audio only** then keeps the sound as the site sends it, not as mp3.

To get ffmpeg, do one of these:

- Tick ffmpeg in the installer. The installer shows this only if it finds no ffmpeg on your PC.
- Click **Settings > Video sites > Install ffmpeg**. This button shows only if Accipio finds no ffmpeg.
- Run `winget install Gyan.FFmpeg` in a terminal.
- Put `ffmpeg.exe` in a folder named `ffmpeg` beside `Accipio.exe`.

**Settings > Video sites** shows which ffmpeg Accipio uses. **Browse…** chooses another one. **Find automatically** goes back to the one that Accipio finds.

## Playlists

Accipio never downloads a playlist before you say yes.

- **A video that is part of a playlist:** Accipio downloads the video, and asks if you want the others too.
- **A link to a playlist:** nothing downloads until you choose **Download all**.
- **A YouTube Mix:** Accipio downloads only the one video. YouTube makes such a list longer all the time.

To stop the question for a video, clear **When a video link comes from a playlist, offer the rest of the playlist** under **Settings > Video sites**.

## When a site stops working

Video sites change often. A newer yt-dlp usually helps.

1. Choose **Tools > Update yt-dlp…**.
2. Restart Accipio when it asks. Downloads continue after the restart.

You do not need a new version of Accipio for this.
