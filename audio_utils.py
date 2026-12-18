from io import BytesIO
import os
import subprocess

import imageio_ffmpeg


def load_audio(path, sample_rate=22050):
    if os.path.splitext(path)[1].lower() != ".mp3":
        import librosa

        return librosa.load(path, sr=sample_rate, mono=True)

    import soundfile

    decoded = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-i",
            path,
            "-f",
            "wav",
            "-acodec",
            "pcm_s16le",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "pipe:1",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    return soundfile.read(BytesIO(decoded.stdout), dtype="float32")
