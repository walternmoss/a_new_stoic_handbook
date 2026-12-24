import argparse
import subprocess
import sys
import time
from pathlib import Path

EPISODES = [
    (
        "podcast_script_01_foundations.md",
        "episode_01_foundations.mp3",
    ),
    (
        "podcast_script_02_the_field.md",
        "episode_02_the_field.mp3",
    ),
    (
        "podcast_script_03_the_fence_impressions_assent_and_preconceptions.md",
        "episode_03_the_fence.mp3",
    ),
    (
        "podcast_script_04_the_fruit.md",
        "episode_04_the_fruit.mp3",
    ),
    (
        "podcast_script_05_gymnasium_part_a_morning_prep_and_midday_vigilance.md",
        "episode_05_gymnasium_part_a.mp3",
    ),
    (
        "podcast_script_06_gymnasium_part_b_evening_review_voluntary_discomfort_and_cosmic_perspective.md",
        "episode_06_gymnasium_part_b.mp3",
    ),
]


def main():
    parser = argparse.ArgumentParser(description="Batch-render Stoic podcast episodes 01-06")
    parser.add_argument("--renderer", type=Path, default=Path("render_podcast-v7.py"))
    parser.add_argument("--scripts-dir", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    parser.add_argument("--gemini-model", default="gemini-3.8-flash-tts")
    parser.add_argument("--host-a-voice", default="Charon")
    parser.add_argument("--host-b-voice", default="Aoede")
    parser.add_argument(
        "--target-rpm",
        type=float,
        default=8.0,
        help="Target maximum requests per minute across the batch (default: 8.0 RPM for Tier 1)",
    )
    parser.add_argument(
        "--episode-cooldown",
        type=float,
        default=15.0,
        help="Seconds to pause between episodes to let rolling RPM/TPM windows clear (default: 15.0s)",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip episodes whose output MP3 already exists",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Force re-synthesis of all turns even if cached WAV segments exist",
    )
    parser.add_argument(
        "--episodes",
        nargs="+",
        type=int,
        default=None,
        help="Optional subset of episode numbers (1-6) to render, e.g. --episodes 1 3 4",
    )
    args = parser.parse_args()

    if not args.renderer.exists():
        raise SystemExit(f"Renderer not found: {args.renderer}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    selected = set(args.episodes) if args.episodes else set(range(1, len(EPISODES) + 1))
    rendered_any = False

    for ep_num, (script_md, out_mp3) in enumerate(EPISODES, start=1):
        if ep_num not in selected:
            continue

        script_path = args.scripts_dir / script_md
        out_path = args.output_dir / out_mp3

        if not script_path.exists():
            print(f"[SKIP] Missing {script_path}")
            continue
        if args.skip_existing and out_path.exists():
            print(f"[SKIP] Already exists: {out_path}")
            continue

        if rendered_any and args.episode_cooldown > 0:
            print(f"\n[COOLDOWN] Waiting {args.episode_cooldown:.1f}s before Episode {ep_num:02d}...")
            time.sleep(args.episode_cooldown)

        print(f"\n=== Rendering Episode {ep_num:02d}: {script_path} -> {out_path} ===")
        cmd = [
            sys.executable,
            str(args.renderer),
            str(script_path),
            "-o",
            str(out_path),
            "--gemini-model",
            args.gemini_model,
            "--host-a-voice",
            args.host_a_voice,
            "--host-b-voice",
            args.host_b_voice,
            "--target-rpm",
            str(args.target_rpm),
        ]
        if args.no_cache:
            cmd.append("--no-cache")

        subprocess.run(cmd, check=True)
        rendered_any = True

    print("\nBatch rendering complete.")


if __name__ == "__main__":
    main()
