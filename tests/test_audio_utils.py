import unittest
from unittest.mock import Mock, patch

import audio_utils


class LoadAudioTests(unittest.TestCase):
    def test_mp3_is_decoded_with_bundled_ffmpeg(self):
        soundfile = Mock()
        soundfile.read.return_value = ("audio", 22050)
        run = Mock()
        get_ffmpeg_exe = Mock(return_value="ffmpeg")
        run.return_value.stdout = b"decoded wav"

        with (
            patch.dict("sys.modules", {"soundfile": soundfile}),
            patch.object(audio_utils.imageio_ffmpeg, "get_ffmpeg_exe", get_ffmpeg_exe),
            patch.object(audio_utils.subprocess, "run", run),
        ):
            result = audio_utils.load_audio("song.MP3")

        self.assertEqual(result, ("audio", 22050))
        get_ffmpeg_exe.assert_called_once_with()
        command = run.call_args.args[0]
        self.assertEqual(command[0], "ffmpeg")
        self.assertIn("song.MP3", command)
        self.assertEqual(command[command.index("-ar") + 1], "22050")
        self.assertEqual(soundfile.read.call_args.args[0].read(), b"decoded wav")
        self.assertEqual(soundfile.read.call_args.kwargs, {"dtype": "float32"})

    def test_non_mp3_audio_keeps_librosa_loader(self):
        librosa = Mock()
        librosa.load.return_value = ("audio", 22050)
        run = Mock()

        with (
            patch.dict("sys.modules", {"librosa": librosa}),
            patch.object(audio_utils.subprocess, "run", run),
        ):
            result = audio_utils.load_audio("song.wav")

        self.assertEqual(result, ("audio", 22050))
        librosa.load.assert_called_once_with("song.wav", sr=22050, mono=True)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
