# Christmas globe TV loop

Requires Python 3 and FFmpeg with the `libx264` encoder (`sudo apt install ffmpeg` on Ubuntu). Keep the original MP4 beside the script.

1. Run `python3 render_globe.py --preview`. Open `christmas_globe_preview.mp4` to see two 16.3-second loops at 1080p. The first repeat is at **0:16**.
2. When you're happy with the preview, run `python3 render_globe.py --full`. This writes `christmas_globe_4k_1hour.mp4`: 60 minutes at 3840 × 2160, 24 fps, with H.264 video and stereo AAC audio. The file is about 11 GB (~24 Mb/s). Use an exFAT- or NTFS-formatted USB drive, because FAT32 can't hold files over 4 GB.

The renderer matches the globe's framing to hide the original zoom at the seam. The video plays at its original speed. To keep the globe empty for about 6 seconds, the renderer cross-dissolves three real-speed repeats of the empty ending, so the snow keeps falling, then dissolves back into the opening. The soundtrack replaces the source audio with an original bell melody, sleigh bells, and synthesized steam chuffs and a whistle.

The input is 1280 × 720 despite its filename. The 4K export uses Lanczos upscaling; it doesn't add native 4K detail. The renderer encodes the visual loop once and repeats it without re-encoding. Re-running either command replaces only that mode's output; the source stays untouched. For continuous playback beyond one hour, enable Repeat on the TV.
