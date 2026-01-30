"""
Body Diagram Service - Maps VLM damage detections to car body diagram coordinates.

Provides:
1. Location-to-coordinate mapping for 3 views (top, left_side, right_side)
2. VLM damage → body mark coordinate resolution
3. LLM condition summary generation
"""

import json
import re
import asyncio
from typing import Optional, List, Dict, Any

import structlog

from app.services.vlm_service import VLMService, VisualAnalysis, get_vlm_service
from app.services.qwen_llm_service import QwenLLMService

logger = structlog.get_logger()


# =============================================================================
# Location-to-Coordinate Mapping (Normalized 0.0–1.0)
# =============================================================================
# Each entry: { "view": str, "x": float, "y": float }
# Coordinates are normalized to a generic sedan outline.

LOCATION_COORDINATE_MAP: Dict[str, Dict[str, Any]] = {
    # ---- TOP VIEW ----
    # Front area
    "front_bumper":             {"view": "top", "x": 0.50, "y": 0.05},
    "front_left_bumper":        {"view": "top", "x": 0.30, "y": 0.05},
    "front_right_bumper":       {"view": "top", "x": 0.70, "y": 0.05},
    "hood":                     {"view": "top", "x": 0.50, "y": 0.15},
    "front_left_fender":        {"view": "top", "x": 0.15, "y": 0.15},
    "front_right_fender":       {"view": "top", "x": 0.85, "y": 0.15},
    "front_left_headlight":     {"view": "top", "x": 0.20, "y": 0.07},
    "front_right_headlight":    {"view": "top", "x": 0.80, "y": 0.07},
    "grille":                   {"view": "top", "x": 0.50, "y": 0.08},
    "windshield":               {"view": "top", "x": 0.50, "y": 0.25},

    # Mid area
    "roof":                     {"view": "top", "x": 0.50, "y": 0.45},
    "left_front_door":          {"view": "top", "x": 0.10, "y": 0.35},
    "right_front_door":         {"view": "top", "x": 0.90, "y": 0.35},
    "left_rear_door":           {"view": "top", "x": 0.10, "y": 0.55},
    "right_rear_door":          {"view": "top", "x": 0.90, "y": 0.55},
    "left_side_mirror":         {"view": "top", "x": 0.05, "y": 0.28},
    "right_side_mirror":        {"view": "top", "x": 0.95, "y": 0.28},
    "left_a_pillar":            {"view": "top", "x": 0.15, "y": 0.27},
    "right_a_pillar":           {"view": "top", "x": 0.85, "y": 0.27},
    "left_b_pillar":            {"view": "top", "x": 0.12, "y": 0.45},
    "right_b_pillar":           {"view": "top", "x": 0.88, "y": 0.45},

    # Rear area
    "rear_windshield":          {"view": "top", "x": 0.50, "y": 0.70},
    "trunk":                    {"view": "top", "x": 0.50, "y": 0.80},
    "rear_bumper":              {"view": "top", "x": 0.50, "y": 0.95},
    "rear_left_bumper":         {"view": "top", "x": 0.30, "y": 0.95},
    "rear_right_bumper":        {"view": "top", "x": 0.70, "y": 0.95},
    "rear_left_fender":         {"view": "top", "x": 0.15, "y": 0.80},
    "rear_right_fender":        {"view": "top", "x": 0.85, "y": 0.80},
    "left_tail_light":          {"view": "top", "x": 0.20, "y": 0.92},
    "right_tail_light":         {"view": "top", "x": 0.80, "y": 0.92},

    # ---- LEFT SIDE VIEW ----
    "left_front_wheel":         {"view": "left_side", "x": 0.20, "y": 0.75},
    "left_rear_wheel":          {"view": "left_side", "x": 0.75, "y": 0.75},
    "left_front_door_side":     {"view": "left_side", "x": 0.35, "y": 0.45},
    "left_rear_door_side":      {"view": "left_side", "x": 0.55, "y": 0.45},
    "left_front_fender_side":   {"view": "left_side", "x": 0.15, "y": 0.50},
    "left_rear_quarter_panel":  {"view": "left_side", "x": 0.80, "y": 0.50},
    "left_rocker_panel":        {"view": "left_side", "x": 0.50, "y": 0.80},
    "left_window_front":        {"view": "left_side", "x": 0.35, "y": 0.25},
    "left_window_rear":         {"view": "left_side", "x": 0.55, "y": 0.25},

    # ---- RIGHT SIDE VIEW ----
    "right_front_wheel":        {"view": "right_side", "x": 0.80, "y": 0.75},
    "right_rear_wheel":         {"view": "right_side", "x": 0.25, "y": 0.75},
    "right_front_door_side":    {"view": "right_side", "x": 0.65, "y": 0.45},
    "right_rear_door_side":     {"view": "right_side", "x": 0.45, "y": 0.45},
    "right_front_fender_side":  {"view": "right_side", "x": 0.85, "y": 0.50},
    "right_rear_quarter_panel": {"view": "right_side", "x": 0.20, "y": 0.50},
    "right_rocker_panel":       {"view": "right_side", "x": 0.50, "y": 0.80},
    "right_window_front":       {"view": "right_side", "x": 0.65, "y": 0.25},
    "right_window_rear":        {"view": "right_side", "x": 0.45, "y": 0.25},
}

# Aliases: VLM may return various descriptions → normalize to canonical keys
LOCATION_ALIASES: Dict[str, str] = {
    # Front
    "front bumper": "front_bumper",
    "front left bumper": "front_left_bumper",
    "front right bumper": "front_right_bumper",
    "bonnet": "hood",
    "hood": "hood",
    "front hood": "hood",
    "left fender": "front_left_fender",
    "right fender": "front_right_fender",
    "front left fender": "front_left_fender",
    "front right fender": "front_right_fender",
    "left headlight": "front_left_headlight",
    "right headlight": "front_right_headlight",
    "front grille": "grille",
    "windshield": "windshield",
    "front windshield": "windshield",
    "windscreen": "windshield",

    # Doors
    "driver door": "left_front_door",
    "passenger door": "left_rear_door",
    "front left door": "left_front_door",
    "front right door": "right_front_door",
    "rear left door": "left_rear_door",
    "rear right door": "right_rear_door",
    "left front door": "left_front_door",
    "left rear door": "left_rear_door",
    "right front door": "right_front_door",
    "right rear door": "right_rear_door",
    "left door": "left_front_door",
    "right door": "right_front_door",

    # Mirrors
    "left mirror": "left_side_mirror",
    "right mirror": "right_side_mirror",
    "driver mirror": "left_side_mirror",
    "side mirror left": "left_side_mirror",
    "side mirror right": "right_side_mirror",
    "left side mirror": "left_side_mirror",
    "right side mirror": "right_side_mirror",

    # Rear
    "rear bumper": "rear_bumper",
    "rear left bumper": "rear_left_bumper",
    "rear right bumper": "rear_right_bumper",
    "boot": "trunk",
    "trunk": "trunk",
    "trunk lid": "trunk",
    "dicky": "trunk",
    "rear windshield": "rear_windshield",
    "rear windscreen": "rear_windshield",
    "left tail light": "left_tail_light",
    "right tail light": "right_tail_light",
    "left taillight": "left_tail_light",
    "right taillight": "right_tail_light",
    "left rear quarter panel": "left_rear_quarter_panel",
    "right rear quarter panel": "right_rear_quarter_panel",
    "rear left fender": "rear_left_fender",
    "rear right fender": "rear_right_fender",

    # Wheels
    "front left wheel": "left_front_wheel",
    "front right wheel": "right_front_wheel",
    "rear left wheel": "left_rear_wheel",
    "rear right wheel": "right_rear_wheel",
    "left front tyre": "left_front_wheel",
    "right front tyre": "right_front_wheel",
    "left rear tyre": "left_rear_wheel",
    "right rear tyre": "right_rear_wheel",
    "left front tire": "left_front_wheel",
    "right front tire": "right_front_wheel",
    "left rear tire": "left_rear_wheel",
    "right rear tire": "right_rear_wheel",

    # Roof
    "roof": "roof",
    "car roof": "roof",
    "top": "roof",

    # Panels / side
    "left rocker panel": "left_rocker_panel",
    "right rocker panel": "right_rocker_panel",
    "left sill": "left_rocker_panel",
    "right sill": "right_rocker_panel",
}

# Damage type normalization
DAMAGE_TYPE_ALIASES: Dict[str, str] = {
    "scratch": "scratch",
    "scratches": "scratch",
    "scratched": "scratch",
    "dent": "dent",
    "dents": "dent",
    "dented": "dent",
    "crack": "crack",
    "cracked": "crack",
    "cracks": "crack",
    "paint damage": "paint_damage",
    "paint chip": "paint_damage",
    "paint peeling": "paint_damage",
    "chipped paint": "paint_damage",
    "faded paint": "paint_damage",
    "rust": "rust",
    "rusted": "rust",
    "corrosion": "rust",
    "broken": "broken",
    "shattered": "broken",
    "smashed": "broken",
    "missing": "missing",
    "missing part": "missing",
    "leak": "other",
    "stain": "other",
    "discoloration": "other",
}

# Severity mapping from VLM terms to our 3-level system
SEVERITY_MAP: Dict[str, str] = {
    "low": "minor",
    "minor": "minor",
    "light": "minor",
    "medium": "moderate",
    "moderate": "moderate",
    "high": "severe",
    "severe": "severe",
    "critical": "severe",
}


def _normalize_location(location_text: str) -> Optional[str]:
    """Normalize a VLM location string to a canonical key."""
    if not location_text:
        return None

    normalized = location_text.strip().lower()
    # Direct alias match
    if normalized in LOCATION_ALIASES:
        return LOCATION_ALIASES[normalized]

    # Underscore version
    underscore = normalized.replace(" ", "_").replace("-", "_")
    if underscore in LOCATION_COORDINATE_MAP:
        return underscore

    # Fuzzy: check if any alias is a substring
    for alias, canonical in LOCATION_ALIASES.items():
        if alias in normalized or normalized in alias:
            return canonical

    logger.debug("Unknown body location from VLM", location=location_text)
    return None


def _normalize_damage_type(description: str) -> str:
    """Extract and normalize damage type from a description string."""
    desc_lower = description.lower()
    for keyword, dtype in DAMAGE_TYPE_ALIASES.items():
        if keyword in desc_lower:
            return dtype
    return "other"


def _normalize_severity(severity: str) -> str:
    """Normalize severity to minor/moderate/severe."""
    return SEVERITY_MAP.get(severity.lower(), "moderate")


def resolve_marks_from_vlm(vlm_analysis: VisualAnalysis) -> List[Dict[str, Any]]:
    """
    Convert VLM VisualAnalysis damage descriptions into body diagram marks
    with normalized coordinates.

    Returns list of body marks:
    [{view, x, y, type, description, severity, notes, ai_detected}]
    """
    marks = []

    for damage in vlm_analysis.damage_descriptions:
        canonical_key = _normalize_location(damage.location)
        if not canonical_key:
            # Can't place on diagram without a known location
            logger.info("Skipping damage without mappable location",
                       description=damage.description, location=damage.location)
            continue

        coords = LOCATION_COORDINATE_MAP[canonical_key]
        marks.append({
            "view": coords["view"],
            "x": coords["x"],
            "y": coords["y"],
            "type": _normalize_damage_type(damage.description),
            "description": damage.description,
            "severity": _normalize_severity(damage.severity),
            "notes": f"Location: {damage.location}" if damage.location else "",
            "ai_detected": True,
        })

    return marks


INTERIOR_PART_KEYWORDS = {
    "seat", "seats", "dashboard", "dash", "steering", "steering wheel",
    "console", "center console", "gear", "gearbox", "pedal", "pedals",
    "carpet", "floor", "headliner", "ceiling", "airbag", "seatbelt",
    "glove box", "infotainment", "radio", "ac", "air conditioning",
    "vent", "vents", "mirror", "rearview", "upholstery", "trim",
}


def generate_notes_from_vlm(vlm_analysis: VisualAnalysis) -> Dict[str, str]:
    """
    Generate exterior and interior conditioning notes from VLM analysis.
    Pure string formatting — no LLM call needed.

    Returns:
        {"exterior_notes": str, "interior_notes": str}
    """
    exterior_lines = []
    interior_lines = []

    # Overall condition
    if vlm_analysis.overall_condition and vlm_analysis.overall_condition != "unknown":
        exterior_lines.append(f"Overall condition: {vlm_analysis.overall_condition}")

    # Visible parts — split into exterior vs interior
    for part in vlm_analysis.visible_parts:
        if part.condition in ("worn", "damaged", "missing"):
            part_lower = part.part_name.lower()
            is_interior = any(kw in part_lower for kw in INTERIOR_PART_KEYWORDS)
            note = f"{part.part_name}: {part.condition}"
            if part.notes:
                note += f" — {part.notes}"
            if is_interior:
                interior_lines.append(note)
            else:
                exterior_lines.append(note)

    # Safety concerns → exterior
    if vlm_analysis.safety_concerns:
        exterior_lines.append("Safety concerns: " + "; ".join(vlm_analysis.safety_concerns))

    # Recommended checks → exterior
    if vlm_analysis.recommended_checks:
        exterior_lines.append("Recommended checks: " + "; ".join(vlm_analysis.recommended_checks))

    # Damage summary → exterior
    damage_count = len(vlm_analysis.damage_descriptions)
    if damage_count > 0:
        severe = sum(1 for d in vlm_analysis.damage_descriptions if d.severity in ("high", "critical", "severe"))
        exterior_lines.append(f"Detected {damage_count} damage area(s), {severe} severe")

    return {
        "exterior_notes": "\n".join(exterior_lines) if exterior_lines else "",
        "interior_notes": "\n".join(interior_lines) if interior_lines else "",
    }


async def generate_condition_summary(
    marks: List[Dict[str, Any]],
    vehicle_info: Dict[str, Any],
) -> str:
    """
    Generate a human-readable condition summary from body marks using LLM.

    Args:
        marks: List of body mark dicts
        vehicle_info: Dict with make, model, year, mileage

    Returns:
        Condition summary string
    """
    if not marks:
        return "No damage marks recorded. Vehicle exterior appears to be in good condition."

    llm = QwenLLMService()

    # Build mark descriptions for the prompt
    mark_lines = []
    for i, m in enumerate(marks, 1):
        line = f"{i}. {m['description']} — {m['severity']} severity on {m['view']} view"
        if m.get("notes"):
            line += f" ({m['notes']})"
        mark_lines.append(line)

    marks_text = "\n".join(mark_lines)
    vehicle_desc = (
        f"{vehicle_info.get('make', 'Unknown')} "
        f"{vehicle_info.get('model', 'Unknown')} "
        f"({vehicle_info.get('year', 'Unknown')}), "
        f"{vehicle_info.get('mileage', 'Unknown')} km"
    )

    system_msg = (
        "You are a vehicle service advisor writing a pre-service condition summary. "
        "Write a concise professional summary (3-5 sentences) of the vehicle's exterior condition "
        "based on the damage marks detected during intake. Mention the most critical items first. "
        "Do NOT use markdown. Output plain text only."
    )
    user_msg = (
        f"Vehicle: {vehicle_desc}\n\n"
        f"Detected damage marks:\n{marks_text}\n\n"
        f"Write a pre-service condition summary for this vehicle."
    )

    try:
        result = await llm.chat_completion_async(
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            max_tokens=300,
            temperature=0.3,
        )
        return result.get("content", "").strip()
    except Exception as e:
        logger.error("Failed to generate condition summary", error=str(e))
        severe_count = sum(1 for m in marks if m["severity"] == "severe")
        moderate_count = sum(1 for m in marks if m["severity"] == "moderate")
        minor_count = sum(1 for m in marks if m["severity"] == "minor")
        return (
            f"Pre-service inspection recorded {len(marks)} damage marks: "
            f"{severe_count} severe, {moderate_count} moderate, {minor_count} minor."
        )
