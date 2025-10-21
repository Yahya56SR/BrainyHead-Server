# Agent Guidelines for Brainy Robot Project

## Commands
- **Run app**: `python brain.py`
- **Run tests**: `python test.py`
- **Install deps**: `pip install -r requirements.txt`

## Code Style
- **Imports**: stdlib → third-party → local, one per line
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Formatting**: 4-space indentation, 80-char line limit
- **Types**: No type hints required (dynamic Python)
- **Error handling**: Use try/except with descriptive print messages
- **Docstrings**: Required for all functions, triple quotes
- **Comments**: Minimal, only when code intent unclear
- **Structure**: Functions first, then FastAPI app, main last

## Project Notes
- Robot control system using FastAPI websockets
- Integrates vision (OpenCV), speech (Google), TTS (pyttsx3)
- Uses Groq API for MachinaScript generation
- JSON-based action format for motor/skill control