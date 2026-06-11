import subprocess
import os
import logging

logger = logging.getLogger(__name__)


def enhance(input_path: str, output_path: str) -> bool:
    """
    Takes an input audio file and applies:
    - Noise reduction (highpass + lowpass filter)
    - Volume normalization
    - Clarity boost (equalizer)
    - Compression (to even out loud/quiet parts)
    Returns True if successful, False if something went wrong.
    """
    try:
        # FFmpeg command with audio enhancement filters
        command = [
            "ffmpeg",
            "-y",                        # Overwrite output if exists
            "-i", input_path,            # Input file
            "-af",                       # Audio filters chain
            (
                "highpass=f=80,"         # Remove low rumble / handling noise below 80Hz
                "lowpass=f=12000,"       # Remove harsh high-freq noise above 12kHz
                "equalizer=f=3000:width_type=o:width=2:g=3,"   # Boost vocal clarity at 3kHz
                "equalizer=f=200:width_type=o:width=2:g=-2,"   # Reduce muddiness at 200Hz
                "acompressor=threshold=-20dB:ratio=4:attack=5:release=50,"  # Compression
                "loudnorm=I=-16:TP=-1.5:LRA=11"  # Loudness normalization (broadcast standard)
            ),
            "-ar", "44100",              # Sample rate: 44.1kHz (CD quality)
            "-ac", "1",                  # Mono output (voice focused)
            "-b:a", "192k",              # Bitrate: 192kbps
            output_path
        ]

        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60  # 60 second timeout
        )

        if result.returncode != 0:
            logger.error(f"FFmpeg error: {result.stderr.decode()}")
            return False

        # Check output file actually exists and has content
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            logger.error("Output file is empty or missing")
            return False

        logger.info(f"Audio enhanced successfully: {output_path}")
        return True

    except subprocess.TimeoutExpired:
        logger.error("FFmpeg timed out — audio file may be too long")
        return False

    except Exception as e:
        logger.error(f"Unexpected error in enhance(): {e}")
        return False


def get_duration(file_path: str) -> float:
    """Get duration of audio file in seconds using FFprobe"""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                file_path
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return float(result.stdout.decode().strip())
    except Exception:
        return 0.0
