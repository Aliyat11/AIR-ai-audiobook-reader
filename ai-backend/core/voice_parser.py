"""
Voice/Tone Markdown Tag Parser

This parser reads special tags in the transcript that look like:

    [voice=narrator,tone=calm]
    This is the narrator speaking.

    [voice=character1,tone=angry]
    "I can't believe you did this!"

It then splits the transcript into structured segments:
[
   VoiceSegment(text="This is the narrator...", voice="narrator", tone="calm"),
   VoiceSegment(text="I can't believe...", voice="character1", tone="angry")
]

This prepares the data for multi-voice or multi-tone TTS in the future.
"""

import re
from dataclasses import dataclass
from typing import List

# Each parsed block becomes a VoiceSegment
@dataclass
class VoiceSegment:
    text: str
    voice: str = "default"
    tone: str = "neutral"


# Regex: detects tags like [voice=narrator,tone=angry]
VOICE_TAG_RE = re.compile(
    r"^\[(?P<params>[^]]+)\]\s*$"
)


def parse_markdown_with_voice_tags(markdown_text: str) -> List[VoiceSegment]:
    """
    Parse a markdown transcript containing optional tags like:

        [voice=narrator,tone=calm]
        This is the narrator speaking.

        [voice=character1,tone=angry]
        "I can't believe you did this!"

    Returns a list of VoiceSegment objects.
    """

    segments: List[VoiceSegment] = []
    current_voice = "default"
    current_tone = "neutral"
    current_lines: List[str] = []

    def flush():
        """Push current buffered lines into a new VoiceSegment."""
        nonlocal current_lines, current_voice, current_tone

        if current_lines:
            combined_text = "\n".join(current_lines).strip()
            if combined_text:
                segments.append(
                    VoiceSegment(
                        text=combined_text,
                        voice=current_voice,
                        tone=current_tone
                    )
                )
        current_lines = []

    # Process line-by-line
    for line in markdown_text.splitlines():
        tag_match = VOICE_TAG_RE.match(line.strip())

        if tag_match:
            # New tag — push the previous segment first
            flush()

            params_raw = tag_match.group("params")
            params_list = [p.strip() for p in params_raw.split(",")]

            # Parse all parameters inside the tag
            for p in params_list:
                if "=" in p:
                    key, value = [x.strip() for x in p.split("=", 1)]
                    if key == "voice":
                        current_voice = value
                    elif key == "tone":
                        current_tone = value

        else:
            # Normal text line = add to current buffer
            current_lines.append(line)

    # Flush remaining text at end
    flush()

    return segments
