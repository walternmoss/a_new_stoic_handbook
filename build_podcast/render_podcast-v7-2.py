import argparse
import os
import random
import re
import shutil
import subprocess
import time
import wave
from collections import deque
from pathlib import Path


def _require_ffmpeg():
    """Verify `ffmpeg` is available on PATH before running `ffmpeg`-backed audio steps."""
    if shutil.which("ffmpeg") is None:
        raise SystemExit(
            "Missing required dependency: `ffmpeg` was not found on PATH.\n"
            "Install it on macOS with: brew install ffmpeg"
        )


def parse_script(script_md: Path) -> list[tuple[str, str]]:
    """Parse **Host A:** / **Host B:** turns into clean verbatim spoken lines."""
    turn_pattern = re.compile(r"^\*\*(Host [AB]):\*\*\s*(.+)$")
    clip_pattern = re.compile(r"\[GREEK_CLIP:\s*([^\]]+)\]")
    segments: list[tuple[str, str]] = []

    for raw_line in script_md.read_text(encoding="utf-8").splitlines():
        match = turn_pattern.match(raw_line.strip())
        if not match:
            continue
        speaker, spoken = match.groups()
        spoken = clip_pattern.sub(r"\1", spoken)
        spoken = re.sub(r"\*[^*]+\*\s*\(([^)]+)\)", r"\1", spoken)
        spoken = re.sub(r"[*_`]", "", spoken)
        spoken = re.sub(r"\s+", " ", spoken).strip()
        if spoken:
            segments.append((speaker, spoken))
    return segments


class AdaptiveRateLimiter:
    """Sliding-window RPM/TPM pacer that slows down dynamically on 429s and recovers gradually."""

    def __init__(
        self,
        target_rpm: float = 8.0,
        target_tpm: int = 8000,
        min_interval_seconds: float = 6.5,
    ):
        self.base_rpm = max(1.0, target_rpm)
        self.current_rpm = self.base_rpm
        self.target_tpm = max(500, target_tpm)
        self.base_min_interval = max(0.5, min_interval_seconds)
        self.current_min_interval = max(self.base_min_interval, 60.0 / self.current_rpm)
        self.request_timestamps: deque[float] = deque()
        self.token_history: deque[tuple[float, int]] = deque()
        self.consecutive_ok = 0

    def _prune(self, now: float):
        cutoff = now - 60.0
        while self.request_timestamps and self.request_timestamps[0] < cutoff:
            self.request_timestamps.popleft()
        while self.token_history and self.token_history[0][0] < cutoff:
            self.token_history.popleft()

    def wait_for_slot(self, estimated_tokens: int = 120):
        while True:
            now = time.monotonic()
            self._prune(now)

            wait_reasons: list[float] = []

            # 1. Minimum spacing between consecutive calls
            if self.request_timestamps:
                since_last = now - self.request_timestamps[-1]
                if since_last < self.current_min_interval:
                    wait_reasons.append(self.current_min_interval - since_last)

            # 2. Sliding 60-second RPM ceiling
            max_reqs = max(1, int(self.current_rpm))
            if len(self.request_timestamps) >= max_reqs:
                wait_reasons.append((self.request_timestamps[0] + 60.2) - now)

            # 3. Sliding 60-second estimated input TPM ceiling
            used_tokens = sum(tok for _, tok in self.token_history)
            if self.token_history and (used_tokens + estimated_tokens) > self.target_tpm:
                wait_reasons.append((self.token_history[0][0] + 60.2) - now)

            sleep_s = max(wait_reasons, default=0.0)
            if sleep_s <= 0.0:
                break
            jitter = random.uniform(0.15, 0.55)
            time.sleep(sleep_s + jitter)

        stamp = time.monotonic()
        self.request_timestamps.append(stamp)
        self.token_history.append((stamp, estimated_tokens))

    def record_success(self):
        self.consecutive_ok += 1
        # Slowly restore pacing toward base target after 6 clean requests
        if self.consecutive_ok >= 6 and self.current_rpm < self.base_rpm:
            self.current_rpm = min(self.base_rpm, self.current_rpm * 1.15)
            self.current_min_interval = max(self.base_min_interval, 60.0 / self.current_rpm)
            self.consecutive_ok = 0

    def record_rate_limit(self):
        self.consecutive_ok = 0
        self.current_rpm = max(2.0, self.current_rpm * 0.70)
        self.current_min_interval = min(30.0, max(self.current_min_interval * 1.35, 60.0 / self.current_rpm))
        print(
            f"    [PACER] Throttling down to {self.current_rpm:.1f} RPM "
            f"(min spacing {self.current_min_interval:.1f}s)"
        )


def render_with_macos_say(segments: list[tuple[str, str]], output_mp3: Path):
    """Zero-cost local prototype using macOS `say` + `ffmpeg`."""
    _require_ffmpeg()

    voice_map = {
        "Host A": "Daniel",
        "Host B": "Samantha",
    }
    tmp_dir = Path("tmp_podcast_segments")
    tmp_dir.mkdir(exist_ok=True)
    concat_lines = []

    for idx, (speaker, text) in enumerate(segments, start=1):
        seg_aiff = tmp_dir / f"seg_{idx:04d}.aiff"
        voice = voice_map[speaker]
        subprocess.run(["say", "-v", voice, "-o", str(seg_aiff), text], check=True)
        concat_lines.append(f"file '{seg_aiff.resolve()}'")

    list_file = tmp_dir / "concat_list.txt"
    list_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(list_file), "-c:a", "libmp3lame", "-b:a", "192k", str(output_mp3),
        ],
        check=True,
    )
    print(f"Rendered {output_mp3} ({len(segments)} turns via macOS say)")


def render_with_google_cloud_tts(segments: list[tuple[str, str]], output_mp3: Path):
    """High-quality neural voices via Google Cloud Text-to-Speech (Chirp 3: HD) + ffmpeg."""
    _require_ffmpeg()
    from google.cloud import texttospeech

    voice_map = {
        "Host A": ("en-US", "en-US-Chirp3-HD-Charon"),
        "Host B": ("en-US", "en-US-Chirp3-HD-Aoede"),
    }
    client = texttospeech.TextToSpeechClient()
    tmp_dir = Path("tmp_podcast_segments")
    tmp_dir.mkdir(exist_ok=True)
    concat_lines = []

    silence_mp3 = tmp_dir / "silence_220ms.mp3"
    if not silence_mp3.exists():
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                "-t", "0.22", "-c:a", "libmp3lame", "-b:a", "192k", str(silence_mp3),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    for idx, (speaker, text) in enumerate(segments, start=1):
        lang_code, voice_name = voice_map[speaker]
        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice = texttospeech.VoiceSelectionParams(language_code=lang_code, name=voice_name)
        audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
        response = client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )
        seg_file = tmp_dir / f"seg_{idx:04d}.mp3"
        seg_file.write_bytes(response.audio_content)
        concat_lines.append(f"file '{seg_file.resolve()}'")
        concat_lines.append(f"file '{silence_mp3.resolve()}'")

    list_file = tmp_dir / "concat_list.txt"
    list_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(list_file), "-c:a", "libmp3lame", "-b:a", "192k", str(output_mp3),
        ],
        check=True,
    )
    print(f"Rendered {output_mp3} ({len(segments)} turns via Cloud TTS Chirp 3: HD)")


def _extract_pcm_frames(audio_bytes: bytes) -> bytes:
    """Return 16-bit mono PCM sample bytes, stripping a WAV header if present."""
    if audio_bytes[:4] == b"RIFF" and len(audio_bytes) > 44:
        idx = audio_bytes.find(b"data")
        if idx != -1 and idx + 8 <= len(audio_bytes):
            chunk_size = int.from_bytes(audio_bytes[idx + 4 : idx + 8], "little")
            start = idx + 8
            return audio_bytes[start : start + chunk_size]
        return audio_bytes[44:]
    return audio_bytes


def _write_pcm_wav(wav_path: Path, pcm_bytes: bytes, sample_rate: int = 24000):
    """Write 16-bit mono PCM bytes to a WAV file using Python's stdlib `wave` module."""
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def _read_pcm_wav(wav_path: Path) -> bytes:
    """Read 16-bit mono PCM frames from an existing cached WAV file."""
    with wave.open(str(wav_path), "rb") as wf:
        return wf.readframes(wf.getnframes())


def _parse_retry_delay_seconds(
    err_text: str,
    attempt: int,
    max_wait_seconds: float = 90.0,
) -> float:
    """Extract server retryDelay if present, capped so we never sleep for hours."""
    match = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", err_text)
    if match:
        delay = float(match.group(1)) + 2.5
        return min(max(delay, 12.0), max_wait_seconds)
    match_proto = re.search(r"retryDelay':\s*'([0-9]+)s'", err_text)
    if match_proto:
        delay = float(match_proto.group(1)) + 2.5
        return min(max(delay, 12.0), max_wait_seconds)
    base = min(15.0 * (2 ** attempt), max_wait_seconds)
    return base + random.uniform(0.5, 2.5)


def _generate_segment_with_retry(
    client,
    model: str,
    contents,
    config,
    pacer: AdaptiveRateLimiter,
    estimated_tokens: int,
    max_retries: int = 10,
    max_wait_seconds: float = 90.0,
):
    """Call generate_content with adaptive pacing, 429/503 backoff, and empty-audio validation."""
    for attempt in range(max_retries + 1):
        pacer.wait_for_slot(estimated_tokens=estimated_tokens)
        try:
            response = client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            # Validate that inline audio payload actually arrived
            candidates = getattr(response, "candidates", None) or []
            if not candidates or not getattr(candidates[0].content, "parts", None):
                raise RuntimeError("503 Empty candidate parts returned by TTS endpoint")
            inline = getattr(candidates[0].content.parts[0], "inline_data", None)
            if not inline or not getattr(inline, "data", None):
                raise RuntimeError("503 Empty inline audio data returned by TTS endpoint")

            pacer.record_success()
            return response
        except Exception as exc:
            msg = str(exc)
            is_rate_limit = "429" in msg or "RESOURCE_EXHAUSTED" in msg
            is_transient = (
                is_rate_limit
                or "503" in msg
                or "UNAVAILABLE" in msg
                or "500" in msg
                or "INTERNAL" in msg
                or "504" in msg
                or "DEADLINE_EXCEEDED" in msg
            )
            if not is_transient or attempt >= max_retries:
                raise
            if is_rate_limit:
                pacer.record_rate_limit()
            wait_s = _parse_retry_delay_seconds(msg, attempt, max_wait_seconds=max_wait_seconds)
            short_reason = msg.splitlines()[0][:180]
            print(
                f"    [RATE LIMIT / TRANSIENT] {short_reason}\n"
                f"    Waiting {wait_s:.1f}s before retry ({attempt + 1}/{max_retries})..."
            )
            time.sleep(wait_s)


def render_with_gemini_tts(
    segments: list[tuple[str, str]],
    output_mp3: Path,
    model: str = "gemini-3.8-flash-tts",
    host_a_voice: str = "Charon",
    host_b_voice: str = "Aoede",
    max_turns: int | None = None,
    target_rpm: float = 8.0,
    target_tpm: int = 8000,
    min_interval_seconds: float = 6.5,
    max_wait_seconds: float = 90.0,
    no_cache: bool = False,
):
    """Render two-host podcast audio using Gemini 3.8 TTS via `google-genai` + stdlib `wave` + `ffmpeg`."""
    _require_ffmpeg()
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise SystemExit("Set GEMINI_API_KEY (or GOOGLE_API_KEY) before using --backend gemini")

    if max_turns is not None:
        segments = segments[:max_turns]

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )

    voice_map = {
        "Host A": host_a_voice,
        "Host B": host_b_voice,
    }
    style_map = {
        "Host A": "warm, thoughtful, steady conversational podcast host, clear articulation",
        "Host B": "engaging, curious, grounded conversational co-host, natural pacing",
    }

    ep_cache_dir = Path("tmp_podcast_segments") / output_mp3.stem
    ep_cache_dir.mkdir(parents=True, exist_ok=True)

    sample_rate = 24000
    combined_pcm = bytearray()
    combined_pcm.extend(b"\x00\x00" * int(sample_rate * 0.40))
    pause_bytes = b"\x00\x00" * int(sample_rate * 0.22)

    is_gemini_38 = "3.8" in model
    pacer = AdaptiveRateLimiter(
        target_rpm=target_rpm,
        target_tpm=target_tpm,
        min_interval_seconds=min_interval_seconds,
    )

    uncached_count = sum(
        1
        for idx, _ in enumerate(segments, start=1)
        if no_cache or not (ep_cache_dir / f"seg_{idx:04d}.wav").exists()
    )
    est_minutes = (uncached_count * pacer.current_min_interval) / 60.0
    print(
        f"Turns: {len(segments)} total ({uncached_count} to synthesize, "
        f"{len(segments) - uncached_count} cached) | Target {target_rpm:.1f} RPM (~{est_minutes:.1f} min)"
    )

    for idx, (speaker, text) in enumerate(segments, start=1):
        seg_wav = ep_cache_dir / f"seg_{idx:04d}.wav"

        if not no_cache and seg_wav.exists() and seg_wav.stat().st_size > 44:
            print(f"[{idx}/{len(segments)}] {speaker}: (cached) {text[:52]}...")
            pcm_frames = _read_pcm_wav(seg_wav)
            combined_pcm.extend(pcm_frames)
            combined_pcm.extend(pause_bytes)
            continue

        print(f"[{idx}/{len(segments)}] {speaker}: {text[:60]}...")
        if is_gemini_38:
            part = types.Part(
                text=text,
                speech_metadata=types.SpeechMetadata(
                    speaker=speaker,
                    style=style_map[speaker],
                ),
            )
            contents = [types.Content(role="user", parts=[part])]
        else:
            contents = (
                "Read the following podcast line aloud in a natural, conversational, thoughtful tone "
                f"without adding commentary: {text}"
            )

        config = types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_map[speaker]
                    )
                )
            ),
        )

        # Estimate ~1 token per 4 chars + ~35 overhead tokens for speech metadata
        est_tokens = max(40, (len(text) // 4) + 35)
        response = _generate_segment_with_retry(
            client=client,
            model=model,
            contents=contents,
            config=config,
            pacer=pacer,
            estimated_tokens=est_tokens,
            max_wait_seconds=max_wait_seconds,
        )

        inline = response.candidates[0].content.parts[0].inline_data
        pcm_frames = _extract_pcm_frames(inline.data)
        _write_pcm_wav(seg_wav, pcm_frames, sample_rate=sample_rate)

        combined_pcm.extend(pcm_frames)
        combined_pcm.extend(pause_bytes)

    full_wav = ep_cache_dir / f"{output_mp3.stem}_combined.wav"
    _write_pcm_wav(full_wav, bytes(combined_pcm), sample_rate=sample_rate)

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(full_wav),
            "-c:a", "libmp3lame", "-b:a", "192k", str(output_mp3),
        ],
        check=True,
    )
    print(f"Rendered {output_mp3} ({len(segments)} turns via {model})")


def main():
    parser = argparse.ArgumentParser(description="Render Stoic Handbook podcast .md to .mp3")
    parser.add_argument("script_md", type=Path, help="Path to podcast_script_*.md")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output .mp3 path")
    parser.add_argument(
        "--backend",
        choices=["gemini", "google", "macos"],
        default="gemini",
        help="TTS backend: gemini (google-genai), google (Cloud TTS), or macos (local say)",
    )
    parser.add_argument(
        "--gemini-model",
        default="gemini-3.8-flash-tts",
        help="Gemini TTS model (default: gemini-3.8-flash-tts; or gemini-3.8-flash-lite-tts)",
    )
    parser.add_argument("--host-a-voice", default="Charon", help="Prebuilt voice name for Host A")
    parser.add_argument("--host-b-voice", default="Aoede", help="Prebuilt voice name for Host B")
    parser.add_argument(
        "--max-turns",
        type=int,
        default=None,
        help="Optional limit on number of turns to render (useful for a quick test clip)",
    )
    parser.add_argument(
        "--target-rpm",
        type=float,
        default=8.0,
        help="Target maximum requests per minute (default: 8.0 RPM for Tier 1 TTS)",
    )
    parser.add_argument(
        "--target-tpm",
        type=int,
        default=8000,
        help="Target maximum estimated input tokens per minute (default: 8000 TPM)",
    )
    parser.add_argument(
        "--min-interval",
        type=float,
        default=6.5,
        help="Minimum seconds between Gemini TTS API calls (default: 6.5s)",
    )
    parser.add_argument(
        "--max-wait",
        type=float,
        default=90.0,
        help="Maximum seconds to sleep on a single retry backoff (default: 90.0s)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Re-synthesize turns even if cached WAV files already exist",
    )
    args = parser.parse_args()

    output_mp3 = args.output or args.script_md.with_suffix(".mp3")
    segments = parse_script(args.script_md)
    if not segments:
        raise SystemExit(f"No **Host A:** / **Host B:** lines found in {args.script_md}")

    if args.backend == "macos":
        render_with_macos_say(segments[: args.max_turns] if args.max_turns else segments, output_mp3)
    elif args.backend == "google":
        render_with_google_cloud_tts(segments[: args.max_turns] if args.max_turns else segments, output_mp3)
    else:
        render_with_gemini_tts(
            segments,
            output_mp3,
            model=args.gemini_model,
            host_a_voice=args.host_a_voice,
            host_b_voice=args.host_b_voice,
            max_turns=args.max_turns,
            target_rpm=args.target_rpm,
            target_tpm=args.target_tpm,
            min_interval_seconds=args.min_interval,
            max_wait_seconds=args.max_wait,
            no_cache=args.no_cache,
        )


if __name__ == "__main__":
    main()
