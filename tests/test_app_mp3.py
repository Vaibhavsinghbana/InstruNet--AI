from io import BytesIO
import math
import os
import struct
import subprocess
import tempfile
import unittest
import wave

import imageio_ffmpeg

import app as instru_net


class Mp3PredictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        wav_path = os.path.join(cls.temp_dir.name, "instrument-tone.wav")
        cls.mp3_path = os.path.join(cls.temp_dir.name, "instrument-tone.mp3")
        sample_rate = 44100

        with wave.open(wav_path, "wb") as audio_file:
            audio_file.setnchannels(1)
            audio_file.setsampwidth(2)
            audio_file.setframerate(sample_rate)
            samples = (
                int(12000 * math.sin(2 * math.pi * 440 * i / sample_rate))
                for i in range(sample_rate * 4)
            )
            audio_file.writeframes(
                b"".join(struct.pack("<h", sample) for sample in samples)
            )

        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-y",
                "-v",
                "error",
                "-i",
                wav_path,
                "-codec:a",
                "libmp3lame",
                cls.mp3_path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def test_mp3_upload_returns_resnet_instrument_predictions(self):
        client = instru_net.app.test_client()
        with open(self.mp3_path, "rb") as audio_file:
            upload_response = client.post(
                "/upload",
                data={"audio": (BytesIO(audio_file.read()), "instrument-tone.mp3")},
                content_type="multipart/form-data",
            )

        self.assertEqual(
            upload_response.status_code,
            200,
            upload_response.get_data(as_text=True),
        )
        filename = upload_response.get_json()["filename"]
        uploaded_path = os.path.join(instru_net.UPLOAD_FOLDER, filename)

        try:
            response = client.post("/analyze", json={"filename": filename})
            self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
            prediction = response.get_json()

            self.assertEqual(
                set(prediction["average"]),
                set(instru_net.INSTRUMENTS),
            )
            self.assertAlmostEqual(sum(prediction["average"].values()), 1.0, places=4)
            self.assertGreater(len(prediction["timeline"]), 0)
            self.assertEqual(
                len(prediction["timeline"][0]["probs"]),
                len(instru_net.INSTRUMENTS),
            )
        finally:
            if os.path.exists(uploaded_path):
                os.remove(uploaded_path)


if __name__ == "__main__":
    unittest.main()
