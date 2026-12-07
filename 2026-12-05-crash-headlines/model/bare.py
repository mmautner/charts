"""Groups for headlines that name an ambiguous model without the make (raw/mediacloud/<make>_bare.jsonl).

Most of these headlines are about something else: Tahoe the lake, Pilot the job, Dakota the state. Each make's bare
headlines are split into groups, and each group's share of real crashes is estimated from a checked random sample
(raw/validation/validation_sample_4_bare.csv; model/validate.py):
  plausible   the model name sits next to a vehicle cue: "a Tacoma", "stolen Tundra", "Corolla crashes", "driver of a Pilot"
  mustang     Ford: any other headline naming a Mustang (most are the car)
  charger     Dodge: any other headline naming a Charger or Challenger
  silverado   Chevrolet: any other headline naming a Silverado, Trailblazer, Blazer or Equinox
  other       everything else
"""
import re

AMBIGUOUS = {
    "chevrolet": ["Malibu", "Tahoe", "Silverado", "Colorado", "Suburban", "Equinox", "Trailblazer", "Blazer", "Express"],
    "ford": ["Explorer", "Escape", "Fusion", "Focus", "Mustang", "Ranger", "Edge", "Taurus", "Expedition", "Transit"],
    "toyota": ["Tacoma", "Tundra", "Corolla", "Highlander", "Avalon"],
    "honda": ["Accord", "Civic", "Pilot", "Odyssey"],
    "nissan": ["Rogue", "Frontier", "Titan", "Versa", "Pathfinder", "Armada"],
    "dodge": ["Charger", "Challenger", "Journey", "Dakota", "Durango", "Caravan"],
    "jeep": ["Wrangler", "Cherokee", "Compass", "Liberty", "Patriot"],
    "gmc": ["Sierra", "Yukon", "Terrain", "Acadia", "Envoy"],
    "hyundai": ["Santa Fe", "Tucson", "Sonata", "Accent", "Genesis"],
    "kia": ["Optima", "Forte", "Soul", "Rio", "Sedona"],
    "chrysler": ["Pacifica", "Town and Country", "Sebring", "300", "200"],
    "subaru": ["Forester", "Outback", "Legacy"],
    "buick": ["Enclave", "Encore", "LaCrosse", "Regal", "Century"],
    "volkswagen": ["Beetle", "Golf", "Atlas"],
    "porsche": ["Cayenne"],
}
SPECIAL = {"ford": ("mustang", r"\bmustang\b"), "dodge": ("charger", r"\b(?:charger|challenger)\b"),
           "chevrolet": ("silverado", r"\b(?:silverado|trailblazer|blazer|equinox)\b")}
_WORDS = (r"black|white|silver|gr[ae]y|red|blue|green|gold|tan|maroon|dark|light|older|new|stolen|speeding|fleeing|"
          r"parked|police|patrol|sheriff'?s?|deputy'?s?|trooper'?s?|unmarked|suspect'?s?")
_VERBS = (r"crash(?:es|ed)?|slams|slammed|plows|plowed|rolls|rolled|flips|flipped|veers|veered|hits|hit|strikes|"
          r"struck|collides|collided|careens|careened|smashes|smashed|driver|drivers|occupants?|overturns|overturned")


def _cue(models):
    m = "|".join(re.escape(x) for x in models)
    return re.compile(rf"\b(?:an?|the|his|her|their|{_WORDS})\s+(?:\d{{4}}\s+)?(?:{m})\b"
                      rf"|\b(?:{m})\s+(?:{_VERBS})\b|\bdriv(?:er|ing) of (?:an?|the) (?:{m})\b", re.I)


_CUES = {k: _cue(v) for k, v in AMBIGUOUS.items()}


def stratum(make, title):
    if _CUES[make].search(title or ""):
        return "plausible"
    if make in SPECIAL and re.search(SPECIAL[make][1], title or "", re.I):
        return SPECIAL[make][0]
    return "other"
