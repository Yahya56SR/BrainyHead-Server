# BrainyHead Server

A robot control system that integrates computer vision, speech recognition, and natural language processing to create an interactive robotic experience.

## Features

- Real-time robot control via WebSocket connections
- Computer vision integration using OpenCV
- Speech recognition with Google Speech API
- Text-to-speech capabilities using pyttsx3
- AI-powered action generation using Groq API
- JSON-based motor and skill control system

## Getting Started

### Prerequisites

- Python 3.8+
- pip package manager
- Required hardware components (robot setup)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/BrainyHead-Server.git
cd BrainyHead-Server
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running the Application

Start the server:
```bash
python brain.py
```

Run tests:
```bash
python test.py
```

## Project Structure

- `brain.py`: The full application in one file

## Development Guidelines

- Follow snake_case for functions and variables
- Use PascalCase for class names
- Maintain 4-space indentation
- Keep lines under 80 characters
- Include docstrings for all functions
- Handle errors with descriptive messages

## API Format

Actions are transmitted in JSON format:
```json
{
    "commands": ["command1", "command2"],
    "script": {} // Machinascript
}
```

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.