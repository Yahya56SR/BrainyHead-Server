import asyncio
import sys
import time
import websockets
import base64
import json
import pyttsx3
from pydub import AudioSegment
import serial as pyserial

try:
    ser = pyserial.serial_for_url('rfc2217://localhost:4000', timeout=1)
    _SERIAL_AVAILABLE = True
except pyserial.SerialException:
    print("Serial port not available. Running in mock mode.")
    _SERIAL_AVAILABLE = False

async def test_websocket():
    uri = "wss://curiously-assured-eft.ngrok-free.app/ws/brain"
    async with websockets.connect(uri) as websocket:
        # Load and encode test.png
        with open("test.jpg", "rb") as f:
            image_bytes = f.read()
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        # Generate TTS audio and encode
        engine = pyttsx3.init(driverName='nsss' if sys.platform == 'darwin' else 'sapi5' if sys.platform == 'win32' else 'espeak')
        engine.save_to_file("Hello robot! Interact with the world.", "test.wav")
        engine.runAndWait()
        # Convert WAV to PCM 16-bit mono 16kHz with proper WAV headers
        audio = AudioSegment.from_wav("test.wav")
        audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
        # Export to WAV format with headers (not raw PCM)
        audio.export("test_converted.wav", format="wav")
        # Read the properly formatted WAV file
        with open("test_converted.wav", "rb") as f:
            audio_bytes = f.read()
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

        # Send data
        data = {"audio": audio_b64, "image": image_b64}
        await websocket.send(json.dumps(data))

        # Receive response
        response = await websocket.recv()
        # print(response)
        print("Received:")
        parsed_response = json.loads(response)
        print("Commands:")
        print("Commands:")
        small_delay_ms = 10
        for command in parsed_response["commands"]:
            if _SERIAL_AVAILABLE:
                ser.write((command + "\n").encode("utf-8"))
            print(command)
            time.sleep(small_delay_ms / 1000)  # Small delay to avoid overwhelming the serial port
        print("Script:")
        print(parsed_response["script"])


asyncio.run(test_websocket())
