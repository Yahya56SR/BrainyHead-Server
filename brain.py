# +--------------------------------------------------------------------+
# |  MachinaScript for Robots v0.3 - WebSocket Server Mode           |
# |                                                                    |
# |  ..:: BRAIN MODULE ::..                                            |
# |                                                                    |
# |  WebSocket server that receives audio & video as base64,          |
# |  generates MachinaScript, parses commands and returns JSON.        |
# |                                                                    |
# |  You are free to use and modify this piece of code,                |
# |  as well as to come up with something totally different.           |
# +--------------------------------------------------------------------+

import logging
import logging.config
import base64
import binascii
import json
import os
from typing import Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from groq import Groq
import time
from gtts import gTTS
import io
from dotenv import load_dotenv
import uvicorn
from pydub import AudioSegment
from pydub import AudioSegment as _AudioSegment
import tempfile

# Constants for audio processing
SAMPLE_RATE_ORIGINAL = 8000  # Original sample rate from ESP32
SAMPLE_RATE_TARGET = 16000  # Target sample rate for Whisper
SAMPLE_WIDTH = 2  # 16-bit audio
CHANNELS = 1  # Mono audio

logging.config.dictConfig(
    {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "()": "uvicorn.logging.DefaultFormatter",
                "fmt": "%(levelprefix)s %(message)s",
                "use_colors": True,
            },
            "access": {
                "()": "uvicorn.logging.AccessFormatter",
                "fmt": '%(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s',
            },
        },
        "handlers": {
            "default": {
                "class": "logging.StreamHandler",
                "formatter": "default",
                "stream": "ext://sys.stderr",
            },
            "access": {
                "class": "logging.StreamHandler",
                "formatter": "access",
                "stream": "ext://sys.stderr",
            },
        },
        "loggers": {
            "uvicorn": {
                "level": "INFO",
                "handlers": ["default"],
                "propagate": False,
            },
            "uvicorn.access": {
                "level": "INFO",
                "handlers": ["access"],
                "propagate": False,
            },
            "Brainy": {
                "level": "INFO",
                "handlers": ["default"],
                "propagate": True,
            },
        },
        "root": {
            "level": "INFO",
            "handlers": ["default"],
        },
    }
)

logger = logging.getLogger("Brainy")
logger.setLevel(logging.INFO)


# Load environment variables from .env file
load_dotenv()

# ╔════════════════ Initialize important code parts ═════════════════╗
# Mapping of motor names to their corresponding ESP32 pins
with open("prompts/motor_mapping.json", "r") as f:
    motor_mapping_data = json.load(f)
    motor_mapping = motor_mapping_data.get("motor_mapping", {})
    motors = list(dict(motor_mapping).keys())


# Initialize FastAPI app
app = FastAPI()

previous_commands = []
# ╚═════════════════════════════════════════════════════════════════╝


# ╔═════════════════ Defining functions to be used ═════════════════╗
def generate_machina_script(base64_image, user_input=""):
    logger.info("Generating MachinaScript actions based on what the robot sees...")
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    try:
        # Get MachinaScript Template
        with open("prompts/machinascript_language_large.txt", "r") as file:
            machina_template = file.read()

        # Get Project Specs
        with open("prompts/machinascript_project_specs.txt", "r") as file:
            project_specs = file.read()

    except FileNotFoundError as e:
        logger.error(f"Error opening the file: {e}")
        return None

    try:
        # Prepare previous commands as a single string (one per line)
        prev_commands_text = ""
        if previous_commands:
            prev_commands_text = "\n".join(previous_commands)

        # Build system and user prompts as plain strings for the Groq chat API
        system_prompt = (
            machina_template
            + "\n\n"
            + project_specs
            + "\n\nPREVIOUS COMMANDS:\n"
            + prev_commands_text
        )

        user_prompt = (
            "USER INPUT: "
            + user_input
            + "\n\nIMAGE_URL: data:image/jpeg;base64,"
            + base64_image
        )

        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            response_format={"type": "json_object"},
        )
        logger.info("MachinaScript generated successfully")
        return str(chat_completion.choices[0].message.content)
    except Exception as e:
        logger.error(f"Error generating MachinaScript: {e}")
        return None


def parse_commands_from_script(script):
    """Parses commands from MachinaScript and returns them in ESP32 command format."""
    try:
        # Parse the JSON script
        script_data = json.loads(script)

        # Extract Machina_Actions
        if "Machina_Actions" not in script_data:
            return {"commands": [], "script": script_data}

        actions = script_data["Machina_Actions"]
        commands = []

        # Parse movements and skills into ESP32 command strings
        for action_key, action in actions.items():
            if not isinstance(action, dict):
                continue

            # Parse movements into servo commands: "move:{channel},{position},{speed}\n"
            if "movements" in action and isinstance(action["movements"], dict):
                for movement_key, movement in action["movements"].items():
                    if isinstance(movement, dict):
                        for motor_name, details in movement.items():
                            if motor_name in motors:
                                # Normalize details format
                                if isinstance(details, int):
                                    details = {"position": details, "speed": "medium"}
                                elif isinstance(details, str):
                                    details = {"position": 90, "speed": details}

                                if isinstance(details, dict):
                                    position = details.get("position")
                                    speed = details.get("speed", "medium")
                                    delay = details.get("delay", 500)
                                    if isinstance(position, int) and isinstance(
                                        speed, str
                                    ):
                                        command = (
                                            f"move:{motor_name},{position},{speed},{delay}\\n"
                                        )
                                        previous_commands.append(command)
                                        commands.append(command)

            # Parse skills into skill commands
            if "useSkills" in action and isinstance(action["useSkills"], dict):
                for skill_key, skill_info in action["useSkills"].items():
                    if not isinstance(skill_info, dict):
                        continue

                    # Extract the actual skill name from the nested structure
                    actual_skill = skill_info.get("skill", "")
                    parameters = skill_info.get("parameters", {})

                    if actual_skill == "say":
                        text = parameters.get("text", "")
                        lang = parameters.get("lang", "en")
                        delay = parameters.get("delay", "500")
                        text_cmd = f"say:{text},{delay}\\n"
                        previous_commands.append(text_cmd)
                        if text:  # Only process if there's text to say
                            audio_b64 = generate_speech_audio_base64(text, lang)

                            command = f"say:{audio_b64},{delay}\\n"
                            commands.append(command)

                    elif actual_skill == "show":
                        emo = parameters.get("emo", "normal")
                        delay = parameters.get("delay", "500")
                        command = f"show:{emo},{delay}\\n"
                        previous_commands.append(command)
                        commands.append(command)
                    elif actual_skill == "look":
                        x = parameters.get("x", "0.0")
                        y = parameters.get("y", "0.0")
                        delay = parameters.get("delay", "500")
                        command = f"look:{x},{y},{delay}\\n"
                        previous_commands.append(command)
                        commands.append(command)
                    elif actual_skill == "blink":
                        delay = parameters.get("delay", "500")
                        command = f"blink,{delay}\\n"
                        previous_commands.append(command)
                        commands.append(command)

        return {"commands": commands, "script": script_data}

    except json.JSONDecodeError as e:
        logger.error(f"Error parsing MachinaScript JSON: {e}")
        return {"commands": [], "script": {"error": str(e)}}
    except Exception as e:
        logger.error(f"Error parsing commands: {e}")
        return {"commands": [], "script": {"error": str(e)}}


def recognize_speech_from_audio(audio_base64: str) -> Optional[str]:
    """
    Recognizes speech from base64-encoded raw PCM audio data.

    Args:
        audio_base64 (str): Base64-encoded raw PCM audio data.

    Returns:
        Optional[str]: The recognized text if successful, None otherwise.

    Raises:
        ValueError: If audio_base64 is empty or invalid.
    """
    if not audio_base64:
        logger.warning("No audio data provided")
        return None

    # Validate base64
    try:
        base64.b64decode(audio_base64)
    except binascii.Error:
        logger.error("Invalid base64 audio data")
        return None

    try:
        # Decode base64 to bytes
        audio_bytes = base64.b64decode(audio_base64)
        if not audio_bytes:
            logger.warning("Decoded audio bytes are empty")
            return None

        # Create AudioSegment from raw PCM data using in-memory buffer
        audio_buffer = io.BytesIO(audio_bytes)
        audio_seg = AudioSegment.from_raw(
            audio_buffer,
            sample_width=SAMPLE_WIDTH,
            frame_rate=SAMPLE_RATE_ORIGINAL,
            channels=CHANNELS,
        )

        # Convert to target sample rate for better Whisper compatibility
        audio_seg = (
            audio_seg.set_frame_rate(SAMPLE_RATE_TARGET)
            .set_channels(CHANNELS)
            .set_sample_width(SAMPLE_WIDTH)
        )

        # Export to a temporary WAV file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav_file:
            audio_seg.export(temp_wav_file.name, format="wav")
            temp_wav_path = temp_wav_file.name

        # Call Groq API for transcription using the temporary file
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        with open(temp_wav_path, "rb") as wav_file:
            transcription = client.audio.transcriptions.create(
                file=wav_file,
                model="whisper-large-v3-turbo",
                response_format="verbose_json",
                timestamp_granularities=["word", "segment"],
                temperature=0.0,
            )

        # Clean up the temporary file
        os.remove(temp_wav_path)

        # Extract text from transcription
        text = getattr(transcription, "text", str(transcription))
        logger.info(f"Recognized speech: {text}")
        return text

    except binascii.Error as e:
        logger.error(f"Invalid base64 audio data: {e}")
        return None
    except Exception as e:
        logger.error(f"Error recognizing speech via Groq: {e}")
        return None


def generate_speech_audio_base64(text: str, lang: str) -> Optional[str]:
    """Generates speech audio from text and returns it as base64-encoded string."""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio_file:
            temp_audio_path = temp_audio_file.name

        tts = gTTS(text=text, lang=lang)
        tts.save(temp_audio_path)

        audio = AudioSegment.from_wav(temp_audio_path)
        audio = (
            audio.set_frame_rate(8000).set_channels(1).set_sample_width(1)
        )  # 8kHz, mono, 8-bit
        audio_bytes = audio.raw_data
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

        os.remove(temp_audio_path)  # Clean up temporary file
        return audio_b64

    except Exception as e:
        logger.error(f"Error generating speech audio: {e}")
        return None

# ╔═════════════════ WebSocket endpoint ═════════════════╗
@app.websocket("/ws/brain")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket client connected")

    try:
        while True:
            # Receive data from client
            data = await websocket.receive_json()

            # Extract audio and image base64 data
            audio_base64 = data.get("audio")
            image_base64 = data.get("image")

            if not image_base64:
                await websocket.send_json(
                    {"error": "No image data provided", "commands": [], "script": {}}
                )
                continue

            # Validate image base64
            try:
                base64.b64decode(image_base64)
            except binascii.Error:
                await websocket.send_json(
                    {"error": "Invalid base64 image data", "commands": [], "script": {}}
                )
                continue

            logger.info("Processing audio and image data...")

            try:
                # Recognize speech from audio if provided
                user_input = (
                    recognize_speech_from_audio(audio_base64) or ""
                    if audio_base64
                    else ""
                )

                # Generate MachinaScript using image data
                machina_script = generate_machina_script(image_base64, user_input)

                if not machina_script:
                    await websocket.send_json(
                        {
                            "error": "No MachinaScript generated",
                            "commands": [],
                            "script": {},
                        }
                    )
                    continue

                # Parse commands from the script
                result = parse_commands_from_script(machina_script)

                # Send response back to client
                await websocket.send_json(result)
                logger.info(f"Sent {len(result['commands'])} commands to client")
                formatted_commands = [
                    f"say: [b64 length: {len(cmd.split(':', 1)[1].split(',')[0])}]" if cmd.startswith("say:") else cmd
                    for cmd in result['commands']
                ]
                logger.info(f"Full commands: {formatted_commands}")

            except Exception as e:
                error_response = {
                    "error": f"Error processing data: {str(e)}",
                    "commands": [],
                    "script": {},
                }
                await websocket.send_json(error_response)
                logger.error(f"Error processing WebSocket data: {e}")

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


# ╚══════════════════════════════════════════════════════╝

# ╔═════════════════ Main execution ═════════════════╗
if __name__ == "__main__":
    logger.info(
        r""" _ _ _                           ()
          ' ) ) )         /                /\                _/_
           / / / __.  _. /_  o ____  __.  /  )  _. __  o _   /
          / ' (_(_/|_(__/ /_<_/ / <_(_/|_/__/__(__/ (_<_/_)_<__
                                                       /
                                                      '
         MachinaScript for Robots v0.3 - WebSocket Server Mode
         Apache License 2024 - Made by Babycommando.
       """
    )

    logger.info("Starting BrainyHead WebSocket Server...")
    logger.info("WebSocket endpoint: ws://localhost:8000/ws/brain")
    logger.info("Send POST data with 'audio' and 'video' base64 fields")

    uvicorn.run("brain:app", host="0.0.0.0", port=8000, reload=False)

# ╚═══════════════════════════════════════════════════╝
