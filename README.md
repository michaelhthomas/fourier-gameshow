# Fourier Transform Music Gameshow

With the power of the Fourier transform and its complement, the inverse Fourier 
transform, we can produce very compressed audio by dropping the less determining
coefficients from the Fourier transformed equation.

## Installation

This project uses the `uv` package manager. To install dependencies and run,
execute 

```
uv run main.py
```

in the project root directory.

## Adding Audio

To add songs (or other audio) to transform, place them in the `audio` directory.

Here's a helpful command to download audio from YouTube using `yt-dlp`:

```
yt-dlp -x --audio-format wav -o ./audio/1.wav "https://www.youtube.com/watch?v=xxxxxxxxxxx"
```

Enjoy!
