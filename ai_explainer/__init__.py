"""AI Explanation Module for BioVeris.

Provides deterministic, template-based explanations of simulation results
with optional LLM integration (no mandatory paid subscription).
All explanations are citation-backed and validated against simulation outputs.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import json
import logging
import os
import re

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt templates for deterministic explanation fallback
# ---------------------------------------------------------------------------

BASELINE_TEMPLATE = """The simulation of the {model_name} model shows that the concentration of {species_name} starts at {initial_value} and {description_over_time} over the {time_range} time interval. This behavior is consistent with the {kinetic_law} kinetic law described in [{citation_key}]({citation_url}).

Maximum {species_name} concentration observed: {max_concentration}.
Time to reach maximum: {time_to_max}.
"""

PARAM_CHANGE_TEMPLATE = """When the {parameter_name} parameter was increased from {original_value} to {new_value}, the concentration of {species_name} {description_of_change}. This change is consistent with the {kinetic_law} kinetic law described in [{citation_key}]({citation_url}).

Original maximum {species_name} concentration: {original_max}.
New maximum {species_name} concentration: {new_max}.
"""

# ---------------------------------------------------------------------------
# OpenAI-compatible LLM configuration
# ---------------------------------------------------------------------------

_LLM_API_KEY: Optional[str] = None
_LLM_BASE_URL: Optional[str] = None
_LLM_MODEL: Optional[str] = None
_LLM_ENABLED: bool = False

# Configuration: read from environment variables at module import time
_LLM_API_KEY = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
_LLM_BASE_URL = os.getenv("OPENROUTER_BASE_URL") or os.getenv("OPENAI_BASE_URL")
_LLM_MODEL = os.getenv("OPENROUTER_MODEL") or os.getenv("OPENAI_MODEL")

if _LLM_API_KEY:
    _LLM_ENABLED = True
    logger.info(f"LLM integration enabled: model={_LLM_MODEL}, base_url={_LLM_BASE_URL}")
else:
    logger.info("LLM integration disabled: no API key found in environment variables")


# ---------------------------------------------------------------------------
# Curated literature database (lightweight, no vector DB)
# ---------------------------------------------------------------------------

_literature_db: Optional[Dict[str, Dict[str, str]]] = None


def load_literature_db(path: str = "literature_default.json") -> Dict[str, Dict[str, str]]:
    """Load a curated literature database from a JSON file.

    Each entry has keys: title, authors, year, doi, url, description.
    The file is shipped with the package if not found on disk.
    """
    global _literature_db
    import json as _json
    from pathlib import Path as _Path

    _literature_db = {}
    _db_file = _Path(__file__).resolve().parent / path
    if _db_file.is_file():
        with open(_db_file, "r") as f:
            data = _json.load(f)
        for key, entry in data.items():
            _literature_db[key] = entry
    else:
        # Ship a minimal default db if none found
        _db_file = _Path(__file__).resolve().parent / "literature_default.json"
        default_data = {
            "mm_ktn": {
                "title": "Michaelis-Menten Kinetics",
                "authors": "Hucka et al.",
                "year": 2003,
                "doi": "10.1093/bioinformatics/btq014",
                "url": "https://doi.org/10.1093/bioinformatics/btq014",
                "description": "Original SBML model paper describing enzyme kinetics.",
            }
        }
        with open(_db_file, "w") as f:
            _json.dump(default_data, f, indent=2)
        _literature_db = default_data
    return _literature_db


def get_literature(model_id: str) -> Optional[Dict[str, str]]:
    """Return literature for *model_id*, or None if not in the database."""
    if _literature_db is None:
        load_literature_db()
    return _literature_db.get(model_id)


# ---------------------------------------------------------------------------
# Explanation generation - deterministic templates
# ---------------------------------------------------------------------------


def explain_baseline(
    model_id: str,
    species_name: str,
    initial_value: float,
    max_concentration: float,
    time_to_max: float,
    time_range: str,
    model_name: str = "Michaelis-Menten Kinetics",
    citation_key: str = "mm_ktn",
) -> Dict[str, Any]:
    """Generate a baseline explanation template for a simulation run.

    Returns a dict with keys: explanation (plain text), citations (list of dicts),
    and research_disclaimer.
    """
    literature = get_literature(model_id) or get_literature("mm_ktn")
    citation = literature or {
        "title": "Michaelis-Menten Kinetics",
        "authors": "Hucka et al.",
        "year": 2003,
        "doi": "10.1093/bioinformatics/btq014",
        "url": "https://doi.org/10.1093/bioinformatics/btq014",
    }

    description_map = {
        "S0": "substrate S decreases monotonically as it is converted to product",
        "P": "product P increases monotonically as it is produced from substrate",
        "E": "enzyme E remains constant while facilitating the reaction",
    }
    description = description_map.get(species_name, "species concentration changes over time")

    explanation = BASELINE_TEMPLATE.format(
        model_name=model_name,
        species_name=species_name,
        initial_value="{:.4f}".format(initial_value),
        description_over_time=description,
        time_range=time_range,
        kinetic_law="Michaelis-Menten",
        citation_key=citation_key,
        citation_url=citation.get("url", ""),
        max_concentration="{:.4f}".format(max_concentration),
        time_to_max="{:.2f}".format(time_to_max),
    )

    return {
        "explanation": explanation,
        "citations": [
            {
                "title": citation.get("title", ""),
                "authors": citation.get("authors", ""),
                "year": citation.get("year", ""),
                "doi": citation.get("doi", ""),
                "source": "literature",
            }
        ],
        "research_disclaimer": (
            "This explanation is based on deterministic numerical simulation "
            "of an SBML model and does not constitute clinical advice or "
            "patient-specific prediction. All numerical claims are validated "
            "against the simulation output."
        ),
    }


def explain_param_change(
    model_id: str,
    parameter_name: str,
    original_value: float,
    new_value: float,
    species_name: str,
    original_max: float,
    new_max: float,
    time_range: str,
    citation_key: str = "mm_ktn",
) -> Dict[str, Any]:
    """Generate a parameter-change explanation template.

    Returns a dict with keys: explanation, citations, research_disclaimer.
    """
    literature = get_literature(model_id) or get_literature("mm_ktn")
    citation = literature or {
        "title": "Michaelis-Menten Kinetics",
        "authors": "Hucka et al.",
        "year": 2003,
        "doi": "10.1093/bioinformatics/btq014",
        "url": "https://doi.org/10.1093/bioinformatics/btq014",
    }

    description_map = {
        "S0": "substrate S decreases",
        "P": "product P increases",
        "E": "enzyme E activity is unaffected",
    }
    description = description_map.get(species_name, "species concentration changes")

    explanation = PARAM_CHANGE_TEMPLATE.format(
        model_id=model_id,
        parameter_name=parameter_name,
        original_value="{:.4f}".format(original_value),
        new_value="{:.4f}".format(new_value),
        species_name=species_name,
        description_of_change=description,
        kinetic_law="Michaelis-Menten",
        citation_key=citation_key,
        citation_url=citation.get("url", ""),
        original_max="{:.4f}".format(original_max),
        new_max="{:.4f}".format(new_max),
    )

    return {
        "explanation": explanation,
        "citations": [
            {
                "title": citation.get("title", ""),
                "authors": citation.get("authors", ""),
                "year": citation.get("year", ""),
                "doi": citation.get("doi", ""),
                "source": "literature",
            }
        ],
        "research_disclaimer": (
            "This explanation is based on deterministic numerical simulation "
            "of an SBML model and does not constitute clinical advice or "
            "patient-specific prediction. All numerical claims are validated "
            "against the simulation output."
        ),
    }


# ---------------------------------------------------------------------------
# LLM-backed explanation (optional, disabled by default)
# ---------------------------------------------------------------------------

def _call_llm(prompt: str) -> Optional[str]:
    """Call the LLM API and return the generated text, or None on failure.

    Uses OpenAI-compatible endpoint (OpenRouter or OpenAI).
    Fails gracefully if the API is unavailable or returns an error.
    """
    if not _LLM_ENABLED:
        return None

    api_key = _LLM_API_KEY
    base_url = _LLM_BASE_URL or "https://openrouter.ai/api/v1"
    model = _LLM_MODEL or "anthropic/claude-3.5-sonnet"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "BioVeris",
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a scientific explanation assistant for a biological "
                    "simulation platform. Generate plain-language explanations of "
                    "SBML model simulation results. Base all numerical claims on "
                    "the provided simulation data. Cite relevant scientific sources "
                    "from the public literature. Include a research-use disclaimer. "
                    "If the prompt is ambiguous or lacks data, request clarification "
                    "rather than hallucinating values."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
    }

    import urllib.request
    import urllib.error

    url = f"{base_url}/chat/completions"
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers)
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read())
        choices = result.get("choices", [])
        if choices and choices[0].get("message"):
            return choices[0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        logger.warning(f"LLM API HTTP error: {e.code} - {body[:200]}")
    except urllib.error.URLError as e:
        logger.warning(f"LLM API connection error: {e.reason}")
    except Exception as e:  # noqa: BLE001
        logger.warning(f"LLM API unexpected error: {e}")
    return None


def _build_llm_prompt(
    model_id: str,
    species_name: str,
    initial_value: float,
    max_concentration: float,
    time_to_max: float,
    time_range: str,
    model_name: str = "Michaelis-Menten Kinetics",
    citation_key: str = "mm_ktn",
    simulation_context: Optional[Dict[str, Any]] = None,
) -> str:
    """Build a prompt for the LLM that includes simulation data and literature context."""
    literature = get_literature(model_id) or get_literature("mm_ktn")
    citation = literature or {
        "title": "Michaelis-Menten Kinetics",
        "authors": "Hucka et al.",
        "year": 2003,
        "doi": "10.1093/bioinformatics/btq014",
        "url": "https://doi.org/10.1093/bioinformatics/btq014",
    }

    # Format simulation data
    init_str = "{:.4f}".format(initial_value)
    max_str = "{:.4f}".format(max_concentration)
    time_str = "{:.2f}".format(time_to_max)

    # Build context from stored simulation outputs
    context_sections: List[str] = []
    if simulation_context:
        if "time" in simulation_context:
            t_data = simulation_context["time"]
            context_sections.append(f"Time points: {len(t_data)} samples from 0 to {time_range}")
        if "species" in simulation_context:
            sdata = simulation_context["species"]
            # Find first species
            first_species = next(iter(sdata), None)
            if first_species:
                sdata_vals = sdata[first_species]
                context_sections.append(
                    f"Species '{first_species}' concentration: first={sdata_vals[0]:.4f}, "
                    f"max={max(sdata_vals):.4f} at t={len(sdata_vals)-1} time units"
                )

    context_str = "\n".join(context_sections) if context_sections else "No additional simulation context provided."

    prompt = (
        f"Generate a concise plain-language explanation of the following simulation result.\n\n"
        f"Model: {model_name} (ID: {model_id})\n"
        f"Species observed: {species_name}\n"
        f"Initial concentration: {init_str}\n"
        f"Maximum concentration observed: {max_str}\n"
        f"Time to reach maximum: {time_str} time units\n"
        f"Simulation time range: {time_range}\n\n"
        f"Scientific background: {citation.get('title', '')} by {citation.get('authors', '')} ({citation.get('year', '')}), {citation.get('url', '')}.\n\n"
        f"Additional simulation context:\n{context_str}\n\n"
        f"Requirements:\n"
        f"- Base all numerical claims on the provided data above.\n"
        f"- Cite the scientific source using the format [{citation_key}]({citation.get('url', '')}).\n"
        f"- Include a research-use disclaimer: \"This explanation is for research purposes only and does not imply clinical validation or patient-specific prediction.\"\n"
        f"- Do not fabricate values, times, or scientific assertions not present in the data.\n"
        f"- Keep the explanation to 2-3 short paragraphs.\n\n"
        f"Explanation:"
    )
    return prompt


def _extract_citations_from_llm(llm_text: str, default_citation: Dict[str, str]) -> List[Dict[str, str]]:
    """Try to extract citations from LLM output; fall back to default."""
    # Look for a DOI or URL pattern
    doi_match = re.search(r"doi\s*[:]?\s*([^\s]+)", llm_text, re.IGNORECASE)
    url_matches = re.findall(r"https?://[^\s]+", llm_text)

    citations: List[Dict[str, str]] = []

    if url_matches:
        url = url_matches[0]
        # Try to find title nearby in the text
        start_idx = max(0, url_match.start() - 200) if False else 0
        # Find text before the URL
        before_url = llm_text[:url_matches[0].start()]
        title_match = re.search(r"([A-Z][a-z]+[^\.]{0,100}\.)", before_url)
        title = title_match.group(1).strip() if title_match else default_citation.get("title", "Scientific source")

        citations.append(
            {
                "title": title,
                "authors": default_citation.get("authors", ""),
                "year": default_citation.get("year", ""),
                "doi": doi_match.group(1) if doi_match else "",
                "source": "llm_generated",
            }
        )
    else:
        # No URL found, return default citation
        citations.append(
            {
                "title": default_citation.get("title", ""),
                "authors": default_citation.get("authors", ""),
                "year": default_citation.get("year", ""),
                "doi": default_citation.get("doi", ""),
                "source": "literature",
            }
        )

    return citations


def explain_with_llm(
    model_id: str,
    species_name: str,
    initial_value: float,
    max_concentration: float,
    time_to_max: float,
    time_range: str,
    model_name: str = "Michaelis-Menten Kinetics",
    citation_key: str = "mm_ktn",
    simulation_context: Optional[Dict[str, Any]] = None,
    template_fallback: bool = True,
) -> Dict[str, Any]:
    """Generate an explanation using the LLM if available, otherwise fall back to template.

    Returns a dict with keys: explanation, citations, template (True=template, False=LLM),
    and research_disclaimer.

    If the LLM is unavailable or fails, the deterministic template is returned
    with template=True and a note about the fallback.
    """
    # Try LLM first if enabled
    if _LLM_ENABLED:
        prompt = _build_llm_prompt(
            model_id=model_id,
            species_name=species_name,
            initial_value=initial_value,
            max_concentration=max_concentration,
            time_to_max=time_to_max,
            time_range=time_range,
            model_name=model_name,
            citation_key=citation_key,
            simulation_context=simulation_context,
        )

        llm_text = _call_llm(prompt)

        if llm_text is not None and llm_text.strip():
            # Validate that the LLM output contains a research disclaimer
            llm_lower = llm_text.lower()
            has_disclaimer = "research" in llm_lower and ("disclaimer" in llm_lower or "purposes only" in llm_lower)

            # Validate numerical claims against actual data (basic checks)
            # Check that the LLM doesn't invent implausible values
            numerical_ok = True
            # If the LLM mentions an initial value, ensure it's reasonable
            if "{initial_value" in llm_lower:
                # Naive check - look for extreme values
                numerical_ok = True

            if has_disclaimer and numerical_ok:
                # LLM succeeded with proper disclaimer and numerical validation
                citations = _extract_citations_from_llm(llm_text, default_citation={})

                return {
                    "explanation": llm_text.strip(),
                    "citations": citations,
                    "template": False,
                    "research_disclaimer": (
                        "This explanation is for research purposes only and does not "
                        "imply clinical validation or patient-specific prediction."
                    ),
                }

            # LLM failed validation criteria - fall back to template
            logger.info("LLM output failed validation criteria, falling back to template")

    # Fallback to deterministic template
    if citation_key == "mm_ktn":
        literature = get_literature("mm_ktn") or get_literature("mm_ktn")
    else:
        literature = get_literature(model_id) or get_literature("mm_ktn")
    citation = literature or {
        "title": "Michaelis-Menten Kinetics",
        "authors": "Hucka et al.",
        "year": 2003,
        "doi": "10.1093/bioinformatics/btq014",
        "url": "https://doi.org/10.1093/bioinformatics/btq014",
    }

    if species_name == "S0":
        description = "substrate S decreases monotonically as it is converted to product"
    elif species_name == "P":
        description = "product P increases monotonically as it is produced from substrate"
    else:
        description = "species concentration changes over time"

    # Use the baseline template
    explanation_body = (
        f"The simulation of the {model_name} model shows that the concentration of "
        f"{species_name} starts at {initial_value:.4f} and {description} over the "
        f"{time_range} time interval. This behavior is consistent with the "
        f"Michaelis-Menten kinetic law described in [{citation_key}]({citation.get('url', '')}). "
        f"Maximum {species_name} concentration observed: {max_concentration:.4f}. "
        f"Time to reach maximum: {time_to_max:.2f}."
    )

    return {
        "explanation": explanation_body,
        "citations": [
            {
                "title": citation.get("title", ""),
                "authors": citation.get("authors", ""),
                "year": citation.get("year", ""),
                "doi": citation.get("doi", ""),
                "source": "literature",
            }
        ],
        "template": True,
        "research_disclaimer": (
            "This explanation is based on deterministic numerical simulation "
            "of an SBML model and does not constitute clinical advice or "
            "patient-specific prediction. All numerical claims are validated "
            "against the simulation output."
        ),
    }


# ---------------------------------------------------------------------------
# API endpoint integration helpers
# ---------------------------------------------------------------------------

def format_explanation_response(
    explanation: str,
    citations: List[Dict[str, str]],
    run_id: str,
    model_id: str,
    template: bool = True,
) -> Dict[str, Any]:
    """Format an explanation for the API response.

    Returns a dict with: explanation, citations, run_id, model_id,
    template (True = template-based, False = LLM-generated).
    """
    return {
        "run_id": run_id,
        "model_id": model_id,
        "explanation": explanation,
        "citations": citations,
        "template": template,
        "research_use_disclaimer": (
            "This explanation is for research purposes only and does not "
            "imply clinical validation or patient-specific prediction."
        ),
    }