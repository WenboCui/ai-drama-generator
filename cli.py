#!/usr/bin/env python3
"""
AI Drama Generator - CLI Tool
Version B: Command-line interface for generating storyboards from scripts.
"""
import argparse
import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.config import load_config
from src.output import project_json
from src.steps.step1_script_to_storyboard import run_step1, parse_characters
from src.steps.step2_image_generation import run_step2
from src.steps.step3_dialogue_generation import run_step3
from src.steps.step4_video_prompt_generation import run_step4
from src.steps.step5_video_generation import run_step5


def cmd_init(args) -> int:
    """Initialize a new project."""
    project_dir = project_json.ensure_project_dir(args.project)
    project_json.init_project(args.project)
    print(f"✅ Project '{args.project}' initialized")
    print(f"   Location: {project_dir}")
    return 0


def cmd_step1(args) -> int:
    """Run Step 1: Script to Storyboard."""
    # Load script from file or argument
    script = ""

    if args.script_file:
        script_path = Path(args.script_file)
        if not script_path.exists():
            print(f"❌ Error: Script file not found: {args.script_file}")
            return 1
        with open(script_path, encoding="utf-8") as f:
            script = f.read()
    elif args.script:
        script = args.script
    else:
        print("❌ Error: Either --script or --script-file is required")
        return 1

    # Ensure project exists
    if not project_json.load_project(args.project):
        print(f"i️  Project '{args.project}' not found. Initializing...")
        project_json.init_project(args.project)

    # Run step 1
    result = run_step1(
        project_name=args.project,
        script=script,
        characters_arg=args.characters or ""
    )

    return 0


def cmd_step2(args) -> int:
    """Run Step 2: Generate scene images."""
    result = run_step2(
        project_name=args.project,
        scene_number=args.scene,
        regenerate=args.regenerate,
    )

    if "error" in result:
        return 1
    return 0


def cmd_step3(args) -> int:
    """Run Step 3: Generate character dialogue."""
    result = run_step3(
        project_name=args.project,
        scene_number=args.scene,
        regenerate=args.regenerate,
    )

    if "error" in result:
        return 1
    return 0


def cmd_step4(args) -> int:
    """Run Step 4: Generate Veo video prompts."""
    result = run_step4(
        project_name=args.project,
        scene_number=args.scene,
        regenerate=args.regenerate,
    )

    if "error" in result:
        return 1
    return 0


def cmd_step5(args) -> int:
    """Run Step 5: Generate video clips via Veo (or Mock)."""
    result = run_step5(
        project_name=args.project,
        scene_number=args.scene,
        regenerate=args.regenerate,
    )

    if "error" in result:
        return 1
    return 0


def cmd_status(args) -> int:
    """Show project status."""
    project = project_json.load_project(args.project)

    if not project:
        print(f"❌ Project '{args.project}' not found")
        return 1

    metadata = project.get("metadata", {})
    print(f"\n📁 Project: {args.project}")
    print(f"   Status: {metadata.get('status', 'unknown')}")
    print(f"   Created: {metadata.get('created_at', 'unknown')}")
    print(f"   Total Scenes: {metadata.get('total_scenes', 0)}")
    print(f"   Characters: {len(project.get('characters', []))}")

    # Show image generation status
    storyboard = project.get("storyboard", [])
    if storyboard and "image_status" in storyboard[0]:
        completed = sum(1 for s in storyboard if s.get("image_status") == "completed")
        failed = sum(1 for s in storyboard if s.get("image_status") == "failed")
        pending = sum(1 for s in storyboard if s.get("image_status") == "pending")
        print(f"   Images: {completed} completed, {failed} failed, {pending} pending")
        if metadata.get("step2_completed_at"):
            print(f"   Step 2 completed: {metadata.get('step2_completed_at')}")

    return 0


def cmd_show(args) -> int:
    """Show full project JSON."""
    import json

    project = project_json.load_project(args.project)

    if not project:
        print(f"❌ Project '{args.project}' not found")
        return 1

    print(json.dumps(project, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AI Drama Generator - CLI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize a new project")
    init_parser.add_argument("--project", required=True, help="Project name")

    # step1 command
    step1_parser = subparsers.add_parser("step1", help="Run Step 1: Script → Storyboard")
    step1_parser.add_argument("--project", required=True, help="Project name")
    step1_parser.add_argument("--script", help="Script text (or use --script-file)")
    step1_parser.add_argument("--script-file", help="Path to script .txt file")
    step1_parser.add_argument("--characters", help="Characters: name:/path/to/image.png,name:/path")

    # step2 command
    step2_parser = subparsers.add_parser("step2", help="Run Step 2: Generate scene images")
    step2_parser.add_argument("--project", required=True, help="Project name")
    step2_parser.add_argument("--scene", type=int, help="Regenerate a specific scene number (1-based)")
    step2_parser.add_argument("--regenerate", action="store_true", help="Regenerate all images even if they exist")

    # step3 command
    step3_parser = subparsers.add_parser("step3", help="Run Step 3: Generate character dialogue")
    step3_parser.add_argument("--project", required=True, help="Project name")
    step3_parser.add_argument("--scene", type=int, help="Regenerate a specific scene number (1-based)")
    step3_parser.add_argument("--regenerate", action="store_true", help="Regenerate all dialogue even if it exists")

    # step4 command
    step4_parser = subparsers.add_parser("step4", help="Run Step 4: Generate Veo video prompts")
    step4_parser.add_argument("--project", required=True, help="Project name")
    step4_parser.add_argument("--scene", type=int, help="Regenerate a specific scene number (1-based)")
    step4_parser.add_argument("--regenerate", action="store_true", help="Regenerate all video prompts even if they exist")

    # step5 command
    step5_parser = subparsers.add_parser("step5", help="Run Step 5: Generate video clips (Veo or Mock)")
    step5_parser.add_argument("--project", required=True, help="Project name")
    step5_parser.add_argument("--scene", type=int, help="Regenerate a specific scene number (1-based)")
    step5_parser.add_argument("--regenerate", action="store_true", help="Regenerate all videos even if they exist")

    # status command
    status_parser = subparsers.add_parser("status", help="Show project status")
    status_parser.add_argument("--project", required=True, help="Project name")

    # show command
    show_parser = subparsers.add_parser("show", help="Show full project JSON")
    show_parser.add_argument("--project", required=True, help="Project name")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Route to handler
    commands = {
        "init": cmd_init,
        "step1": cmd_step1,
        "step2": cmd_step2,
        "step3": cmd_step3,
        "step4": cmd_step4,
        "step5": cmd_step5,
        "status": cmd_status,
        "show": cmd_show
    }

    handler = commands.get(args.command)
    if handler:
        return handler(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
