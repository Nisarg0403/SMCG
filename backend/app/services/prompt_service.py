from typing import Optional

from app.schemas.caption import PersonalizationSettings

AUDIENCE_LABELS = {
    "general": "General audience (broadly relatable and clear)",
    "friends_family": "Friends and family (warm, personal, and authentic)",
    "professionals": "Professionals and peers (insightful, polished, and credible)",
    "customers": "Customers and potential buyers (value-focused, clear, and inviting)",
    "students": "Students and learners (relatable, motivating, and approachable)",
    "content_creators": "Content creators (engaging, community-oriented, and creative)",
    "travel_enthusiasts": "Travel enthusiasts (evocative, experiential, and inspiring)",
}

LANGUAGE_INSTRUCTIONS = {
    "english": "Write naturally in English.",
    "hindi": "Write naturally in Hindi (Devanagari script) with culturally natural phrasing — never awkward word-for-word translation. Use relevant hashtags in Hindi/English as natural on the platform.",
    "gujarati": "Write naturally in Gujarati (Gujarati script) with authentic, fluent phrasing — never awkward word-for-word translation. Use relevant hashtags in Gujarati/English as natural on the platform.",
    "hinglish": "Write naturally in Hinglish (conversational Hindi written in Latin/Roman script mixed with natural English words). Keep hashtags relevant and natural.",
}


def build_media_context_block(
    description: Optional[str],
    media_type: str = "none",
    video_frame_timestamps: Optional[list[str]] = None,
) -> str:
    """Build media and description grounding instructions."""
    lines: list[str] = []

    if media_type == "image":
        lines.append(
            "- Analyze the uploaded image carefully: identify visible objects, environment, "
            "surroundings, activities, visual mood, and scenery."
        )
    elif media_type == "video":
        if video_frame_timestamps:
            ts_list = ", ".join(video_frame_timestamps)
            lines.append(
                f"- The attached images are chronological frames extracted from ONE continuous video "
                f"at timestamps [{ts_list}] (covering beginning, middle, and end)."
            )
            lines.append(
                "- Synthesize them into a single cohesive understanding of the entire video: "
                "scenes, movement, activities, environment, objects, people, mood, scene transitions, "
                "and overall visual story. Do NOT treat each frame as an unrelated image."
            )
        else:
            lines.append(
                "- Analyze the entire uploaded video carefully (not just the opening frame): "
                "identify scenes, visible activities, movement and actions, environment, objects, "
                "people, mood/atmosphere, transitions between scenes, and the overall visual story."
            )
        lines.append(
            "- Note: Captions are based on visual video content and any supplied text description "
            "(do not claim to hear speech or audio)."
        )

    if description and description.strip():
        lines.append(f'- Incorporate the user\'s provided description: "{description.strip()}"')
        if media_type in ("image", "video"):
            lines.append(
                f"- Combine your visual understanding of the {media_type} with the user's description "
                "so the captions reflect the intended message, mood, and personal context."
            )

    return "\n".join(lines)


def build_personalization_block(
    settings: Optional[PersonalizationSettings],
    platform: str,
) -> str:
    """Build personalization instructions tailored for the target platform."""
    s = settings or PersonalizationSettings()
    audience_desc = AUDIENCE_LABELS.get(s.audience, s.audience)
    lang_desc = LANGUAGE_INSTRUCTIONS.get(s.language, f"Write naturally in {s.language}.")

    if s.emoji_preference == "no":
        emoji_rule = "Do NOT use any emojis."
    elif s.emoji_preference == "yes":
        if platform == "linkedin":
            emoji_rule = "Include emojis sparingly (1-2 subtle, professional emojis max — avoid excessive emoji usage)."
        else:
            emoji_rule = "Use expressive, relevant emojis to enhance the caption."
    else:
        if platform == "linkedin":
            emoji_rule = "Avoid excessive emojis (use none or at most 1-2 subtle ones if truly fitting)."
        else:
            emoji_rule = "Use emojis naturally where appropriate without overdoing it."

    if platform == "x":
        length_rule = (
            f"Requested length: {s.caption_length}, while strictly respecting X's ~280-character "
            "total limit (caption + hashtags combined)."
        )
    else:
        length_map = {
            "short": "Keep each caption concise and punchy (1-2 short sentences).",
            "medium": "Use a balanced medium length (2-4 engaging sentences).",
            "detailed": "Write a richer, more expressive caption (4-6 well-paced sentences with depth).",
        }
        length_rule = length_map[s.caption_length]

    cta_line = (
        f'- Optional Call to Action: Naturally weave in "{s.cta}" where it fits organically (do not force it into every single caption if unnatural).'
        if s.cta
        else "- Call to Action: None specified."
    )

    return f"""Personalization Preferences:
- Tone: {s.tone.capitalize()} (adapt writing style without altering factual context).
- Language: {lang_desc}
- Target Audience: {audience_desc}.
- Emoji Preference: {emoji_rule}
- Length Preference: {length_rule}
{cta_line}"""


def build_diversity_block() -> str:
    return """Output Diversity & Grounding:
- Option 1: Natural and simple.
- Option 2: Creative and expressive.
- Option 3: Distinctive and engaging.
- Do NOT paraphrase the same caption three times; each option must offer genuinely different wording and angle.
- Strict Grounding Rule: Do NOT invent locations, names, personal experiences, achievements, or unsupported details not present in the media or description."""
