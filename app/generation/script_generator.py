from typing import Tuple
from app.api.models.requests import SupportedQueries

TEMPLATES = {
    SupportedQueries.PH: (
        "The pH scale measures how acidic or basic a solution is. "
        "It ranges from 0 to 14, where 7 is neutral. "
        "Values below 7 are acidic and those above 7 are basic. "
        "Acids have higher concentrations of hydrogen ions (H+), while bases have more hydroxide ions (OH-)."
    ),
    SupportedQueries.COVALENT: (
        "Atoms form covalent bonds by sharing pairs of electrons to achieve stable electron configurations. "
        "Sharing electrons allows both atoms to fill their outer shells, lowering overall energy and creating a stable molecule."
    ),
    SupportedQueries.IONIC_VS_COVALENT: (
        "Ionic bonding involves transfer of electrons and electrostatic attraction between ions, while covalent bonding involves sharing electrons between atoms. "
        "Ionic bonds typically form between metals and nonmetals and create crystal lattices; covalent bonds form molecules with shared electron pairs."
    ),
}

async def generate_script(query: str, tone: str = "concise") -> Tuple[str, int]:
    """Return (script_text, estimated_duration_seconds).

    This function prefers curated templates for known queries but will
    generate a reasonable generic educational script for arbitrary queries
    so the service can accept free-text topics beyond the three defaults.
    """
    text = TEMPLATES.get(query)
    if not text:
        # Generic fallback script: concise educational overview structure.
        # This keeps the service flexible while allowing future LLM integration.
        text = (
            f"{query}. "
            "Overview: This topic can be explained in straightforward terms. "
            "Begin with a concise definition or description, then outline the main mechanisms or reasons behind it in simple language. "
            "Provide a short, concrete example or application to illustrate the idea, and finish with a one-sentence takeaway that summarizes why the concept matters."
        )

    # very simple duration estimation: 3 words per second ~
    words = len(text.split())
    estimated = max(30, min(180, int(words / 3)))
    return text, estimated
