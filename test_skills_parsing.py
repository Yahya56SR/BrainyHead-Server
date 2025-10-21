#!/usr/bin/env python3
"""
Test script to verify that skills parsing is working correctly.
"""

import json
import sys
import os

# Add the current directory to the path so we can import brain module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from brain import parse_commands_from_script

# Test MachinaScript with the exact structure from the user's example
test_script = """{
  "Machina_Actions": {
    "action_1": {
      "thought": "Looking at the objects",
      "movements": {
        "move_1": {
          "neckXY": 90,
          "neckXZ": 90,
          "neckYZ": 90,
          "speed": "medium"
        }
      },
      "useSkills": {}
    },
    "action_2": {
      "thought": "Focusing on the blue sphere",
      "movements": {
        "move_1": {
          "neckXY": 80,
          "neckXZ": 100,
          "neckYZ": 90,
          "speed": "slow"
        }
      },
      "useSkills": {
        "1": {
          "skill": "look",
          "parameters": {
            "x": "0.2",
            "y": "0.5"
          }
        }
      }
    },
    "action_3": {
      "thought": "Focusing on the green sphere",
      "movements": {
        "move_1": {
          "neckXY": 100,
          "neckXZ": 80,
          "neckYZ": 90,
          "speed": "slow"
        }
      },
      "useSkills": {
        "1": {
          "skill": "look",
          "parameters": {
            "x": "-0.2",
            "y": "-0.5"
          }
        }
      }
    },
    "action_4": {
      "thought": "Looking at the cube",
      "movements": {
        "move_1": {
          "neckXY": 90,
          "neckXZ": 90,
          "neckYZ": 90,
          "speed": "medium"
        }
      },
      "useSkills": {
        "1": {
          "skill": "look",
          "parameters": {
            "x": "0",
            "y": "0"
          }
        }
      }
    },
    "action_5": {
      "thought": "Blinking with curiosity",
      "movements": {},
      "useSkills": {
        "1": {
          "skill": "blink"
        }
      }
    }
  }
}"""


def test_skills_parsing():
    print("Testing skills parsing with the provided MachinaScript...")
    print("=" * 60)

    # Parse the commands
    result = parse_commands_from_script(test_script)

    # Check results
    commands = result.get("commands", [])
    script_data = result.get("script", {})

    print(f"Total commands generated: {len(commands)}")
    print("\nCommands:")
    for i, cmd in enumerate(commands, 1):
        print(f"  {i:2d}. {cmd.strip()}")

    # Check if skills are being parsed correctly
    skill_commands = [
        cmd
        for cmd in commands
        if any(skill in cmd for skill in ["look:", "blink;", "show:", "say:"])
    ]

    print(f"\nSkill commands found: {len(skill_commands)}")
    for i, cmd in enumerate(skill_commands, 1):
        print(f"  {i}. {cmd.strip()}")

    # Verify expected skills are present
    expected_skills = [
        'look:{"0.2", "0.5"}',  # action_2 look skill
        'look:{"-0.2", "-0.5"}',  # action_3 look skill
        'look:{"0", "0"}',  # action_4 look skill
        "blink;",  # action_5 blink skill
    ]

    print("\nExpected skill commands:")
    for expected in expected_skills:
        found = any(expected in cmd for cmd in commands)
        status = "✓ FOUND" if found else "✗ MISSING"
        print(f"  {status}: {expected}")

    # Summary
    print("\n" + "=" * 60)
    if len(skill_commands) >= 4:
        print("✅ SUCCESS: Skills are being parsed correctly!")
        print(f"   Found {len(skill_commands)} skill commands")
    else:
        print("❌ FAILURE: Skills are not being parsed correctly.")
        print(
            f"   Only found {len(skill_commands)} skill commands, expected at least 4"
        )

    return len(skill_commands) >= 4


if __name__ == "__main__":
    success = test_skills_parsing()
    sys.exit(0 if success else 1)
