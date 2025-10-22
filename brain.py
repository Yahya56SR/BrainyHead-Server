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

import base64
import binascii
import json
import asyncio
import os
from typing import Dict, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from groq import Groq
import cv2
import time
import pyttsx3
import speech_recognition as sr
import io
from dotenv import load_dotenv
import uvicorn
from pydub import AudioSegment
from pydub import AudioSegment as _AudioSegment
import tempfile
import requests

# Load environment variables from .env file
load_dotenv()

# ╔════════════════ Initialize important code parts ═════════════════╗
# Mapping of motor names to their corresponding Arduino pins
with open("prompts/motor_mapping.json", "r") as f:
    motor_mapping_data = json.load(f)
    motor_mapping = motor_mapping_data.get("motor_mapping", {})

# Initialize the text-to-speech engine
engine = pyttsx3.init()

# Initialize FastAPI app
app = FastAPI()

# ╚═════════════════════════════════════════════════════════════════╝


# ╔═════════════════ Defining functions to be used ═════════════════╗
# def capture_image(image_filename="image.jpg"):
#     """Captures an image using the default camera and saves it to the specified filename."""
#     cap = cv2.VideoCapture(
#         0
#     )  # '0' is usually the default value for the default camera.
#     if not cap.isOpened():
#         raise IOError("Cannot open webcam")
#     ret, frame = cap.read()  # Capture a single frame
#     if ret:
#         cv2.imwrite(image_filename, frame)  # Save the captured frame to disk
#         print("Image captured and saved as", image_filename)
#     else:
#         print("Failed to capture image")
#     cap.release()  # Release the camera


# def encode_image_to_base64(path):
#     """Encodes an image file to base64 format."""
#     try:
#         # Clean the path by removing quotes if present
#         clean_path = path.strip("'\"")
#         with open(clean_path, "rb") as image_file:
#             return base64.b64encode(image_file.read()).decode("utf-8")
#     except FileNotFoundError:
#         print(f"Image file not found: {path}")
#         return None
#     except Exception as e:
#         print(f"Error reading the image: {e}")
#         return None


# Function to generate MachinaScript using Groq Llama 3.2 model
def generate_machina_script(base64_image, user_input=""):
    print("Generating MachinaScript actions based on what the robot sees...")
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    try:
        # Get MachinaScript Template
        with open("prompts/machinascript_language_large.txt", "r") as file:
            machina_template = file.read()

        # Get Project Specs
        with open("prompts/machinascript_project_specs.txt", "r") as file:
            project_specs = file.read()

    except FileNotFoundError as e:
        print(f"Error opening the file: {e}")
        return

    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": [
                    {
                        "type": "text",
                        "text": machina_template + "\n" + project_specs + "\n",
                    }
                ],
            },
            {
                "role": "user",
                "content": [
                    # pass the txt files to the prompt
                    {
                        "type": "text",
                        "text": "USER INPUT: " + user_input.lower().strip(),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                    },
                ],
            },
        ],
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        response_format={"type": "json_object"},
    )
    print("MachinaScript generated:", chat_completion.choices[0].message.content)
    return str(chat_completion.choices[0].message.content)


# Parse and execute MachinaScript
# def execute_machina_script(script):
#     """Parses the MachinaScript and executes the actions by sending commands to Arduino."""
#     try:
#         actions = json.loads(script)["Machina_Actions"]
#         for action_key, action in actions.items():
#             # Check if action is a dictionary
#             if not isinstance(action, dict):
#                 print(f"Unexpected action format: {action}")
#                 continue

#             # Check for 'movements' key and that it is a dictionary
#             if "movements" in action and isinstance(action["movements"], dict):
#                 execute_movements(action["movements"])
#             else:
#                 print(f"No valid movements found in action {action_key}.")

#             # Check for 'useSkills' key and that it is a dictionary
#             if "useSkills" in action and isinstance(action["useSkills"], dict):
#                 execute_skills(action["useSkills"])
#             else:
#                 print(f"No valid skills found in action {action_key}.")

#     except json.JSONDecodeError as e:
#         print(f"Error parsing MachinaScript JSON: {e}")
#     except KeyError as e:
#         print(f"Missing expected key in MachinaScript: {e}")
#     except TypeError as e:
#         print(f"Type error while executing MachinaScript: {e}")


# def execute_movements(movements):
#     """Generates and sends the movement commands to the Arduino."""
#     if not isinstance(movements, dict):
#         print(f"Unexpected movements format: {movements}")
#         return

#     for movement_key, movement in movements.items():
#         if not isinstance(movement, dict):
#             print(f"Unexpected movement format: {movement}")
#             continue

#         for motor_name, details in movement.items():
#             # Normalize details if it's not already a dictionary
#             if isinstance(details, int):
#                 # Assume it's a position; set a default speed
#                 details = {"position": details, "speed": "medium"}
#             elif isinstance(details, str):
#                 # Assume it's a speed command without position, set a default position
#                 details = {"position": 90, "speed": details}
#             elif not isinstance(details, dict):
#                 print(f"Invalid motor details format: {details}")
#                 continue

#             if motor_name in motor_mapping:
#                 pin = motor_mapping[motor_name]
#                 try:
#                     # Validate details before accessing keys
#                     position = details.get("position", None)
#                     speed = details.get("speed", "medium")
#                     if isinstance(position, int) and isinstance(speed, str):
#                         command = f"{pin},{position},{speed}\n"
#                         print("Executing: ", command)
#                         send_to_arduino(command)
#                         time.sleep(1)  # Adjust as needed for movement duration
#                     else:
#                         print(f"Invalid data types in details: {details}")
#                 except KeyError as e:
#                     print(f"Missing key in movement details: {e}")


# ==== Skills ====
# def execute_skills(skills_dict):
#     """Executes the defined skills based on the MachinaScript output."""
#     for skill_key, skill_info in skills_dict.items():
#         if skill_key == "photograph":
#             take_picture()
#         elif skill_key == "blink_led":
#             print("Blinking LED (skill not implemented).")
#         elif skill_key == "say":
#             text = skill_info.get("parameters", {}).get("text", "No text provided.")
#             print(f"Executing: Saying '{text}'")
#             say(text)


# def take_picture():
#     """Simulates taking a picture."""
#     print("Taking a picture with the webcam and...")


# def say(text):
#     """Speaks the given text using text-to-speech."""
#     engine.say(text)
#     engine.runAndWait()


def parse_commands_from_script(script):
    """Parses commands from MachinaScript and returns them in Arduino command format."""
    try:
        # Parse the JSON script
        script_data = json.loads(script)

        # Extract Machina_Actions
        if "Machina_Actions" not in script_data:
            return {"commands": [], "script": script_data}

        actions = script_data["Machina_Actions"]
        commands = []

        # Parse movements and skills into Arduino command strings
        for action_key, action in actions.items():
            if not isinstance(action, dict):
                continue

            # Parse movements into servo commands: "move:{channel},{position},{speed}\n"
            if "movements" in action and isinstance(action["movements"], dict):
                for movement_key, movement in action["movements"].items():
                    if isinstance(movement, dict):
                        for motor_name, details in movement.items():
                            if motor_name in motor_mapping:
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
                                        pin = motor_mapping[motor_name]
                                        command = f"move:{pin},{position},{speed},{delay}\\n"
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
                        if text:  # Only process if there's text to say
                            tts_url = f"http://translate.google.com/translate_tts?ie=UTF-8&q={text}&tl={lang}&client=tw-ob"
                            response = requests.get(tts_url, headers={"User-Agent": "Mozilla/5.0"})
                            if response.status_code == 200:
                                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_audio_file:
                                    temp_audio_file.write(response.content)
                                    temp_audio_path = temp_audio_file.name

                                audio = AudioSegment.from_mp3(temp_audio_path)
                                audio = audio.set_frame_rate(8000).set_channels(1).set_sample_width(1)
                                audio_bytes = audio.raw_data
                                audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

                                command = f'say:{audio_b64},{delay}\\n'
                                commands.append(command)

                                os.remove(temp_audio_path)  # Clean up temporary file
                    elif actual_skill == "show":
                        emo = parameters.get("emo", "normal")
                        delay = parameters.get("delay", "500")
                        command = f'show:{emo},{delay}\\n'
                        commands.append(command)
                    elif actual_skill == "look":
                        x = parameters.get("x", "0.0")
                        y = parameters.get("y", "0.0")
                        delay = parameters.get("delay", "500")
                        command = f'look:{x},{y},{delay}\\n'
                        commands.append(command)
                    elif actual_skill == "blink":
                        delay = parameters.get("delay", "500")
                        command = f'blink,{delay}\\n'
                        commands.append(command)

        return {"commands": commands, "script": script_data}

    except json.JSONDecodeError as e:
        print(f"Error parsing MachinaScript JSON: {e}")
        return {"commands": [], "script": {"error": str(e)}}
    except Exception as e:
        print(f"Error parsing commands: {e}")
        return {"commands": [], "script": {"error": str(e)}}


def recognize_speech_from_audio(audio_base64):
    """Recognizes speech from base64-encoded audio data."""
    try:
        # Decode base64 to bytes
        audio_bytes = base64.b64decode(audio_base64)
    
        # Use pydub to normalize to WAV 16k mono for best compatibility/latency.
        # pydub accepts file-like objects via BytesIO.
        audio_io = io.BytesIO(audio_bytes)
        try:
            audio_seg = AudioSegment.from_file(audio_io)
        except Exception:
            # If pydub can't detect format, try forcing wav
            audio_io.seek(0)
            audio_seg = AudioSegment.from_wav(audio_io)
    
        # Convert to 16k mono WAV
        # Convert to 16 kHz, mono, 16-bit (suitable for FLAC)
        audio_seg = audio_seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
    
        # Write to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".flac") as tmp:
            temp_path = tmp.name
            audio_seg.export(temp_path, format="flac")

        # Call Groq API with an open file object (recommended pattern in docs)
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        with open(temp_path, "rb") as f:
            transcription = client.audio.transcriptions.create(
                file=f,  # file-like object
                model="whisper-large-v3-turbo",
                response_format="verbose_json",  # use verbose_json to get timestamps/metadata
                timestamp_granularities=["word", "segment"],
                temperature=0.0,
            )
    
        # transcription can be an object; try to access text safely
        # If it's an object with a 'text' attribute or key, use it.
        text = transcription.text
    
        return text
    except (binascii.Error, ValueError):
        print("Invalid base64 audio data")
        return ""
    except Exception as e:
        print(f"Error recognizing speech via Groq: {e}")
        return ""
    finally:
        # Clean up temp file if it exists
        try:
            if "temp_path" in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass

# ══════════════


# Main function to process an image and generate MachinaScript
# def process_image(path):
#     base64_image = encode_image_to_base64(path)
#     machina_script = generate_machina_script(base64_image)
#     return machina_script


# ╔═════════════════ WebSocket endpoint ═════════════════╗
@app.websocket("/ws/brain")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("WebSocket client connected")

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

            print("Processing audio and image data...")

            try:
                # Recognize speech from audio if provided
                user_input = recognize_speech_from_audio(audio_base64) if audio_base64 else ""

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

                # Clean the MachinaScript string
                cleaned_machina_script = machina_script.replace("\n", "").replace(
                    "\\", ""
                )

                # Parse commands from the script
                result = parse_commands_from_script(cleaned_machina_script)

                # Send response back to client
                await websocket.send_json(result)
                print(f"Sent {len(result['commands'])} commands to client")
                print("Full commands:", result["commands"])

            except Exception as e:
                error_response = {
                    "error": f"Error processing data: {str(e)}",
                    "commands": [],
                    "script": {},
                }
                await websocket.send_json(error_response)
                print(f"Error processing WebSocket data: {e}")

    except WebSocketDisconnect:
        print("WebSocket client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")


# ╚══════════════════════════════════════════════════════╝

# ╔═════════════════ Main execution ═════════════════╗
if __name__ == "__main__":
    print(
        r"""
  _ _ _                           ()
 ' ) ) )         /                /\                _/_
  / / / __.  _. /_  o ____  __.  /  )  _. __  o _   /
 / ' (_(_/|_(__/ /_<_/ / <_(_/|_/__/__(__/ (_<_/_)_<__
                                              /
                                             '
MachinaScript for Robots v0.3 - WebSocket Server Mode
Apache License 2024 - Made by Babycommando.
      """
    )

    print("Starting BrainyHead WebSocket Server...")
    print("WebSocket endpoint: ws://localhost:8000/ws/brain")
    print("Send POST data with 'audio' and 'video' base64 fields")

    uvicorn.run("brain:app", host="0.0.0.0", port=8000, reload=True)

# ╚═══════════════════════════════════════════════════╝
