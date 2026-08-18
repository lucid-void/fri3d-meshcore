# Radio presets -- named starting points for the four tunable LoRa parameters.
#
# Two different kinds of constraint are bundled into one preset here, and it matters
# which is which:
#
#   * freq and max_power are REGULATORY. They follow from where the badge physically
#     is, and getting them wrong is a licensing problem, not just a connectivity one.
#   * bw, sf and cr are a NETWORK CONVENTION. They follow from whichever mesh you
#     want to talk to. Two meshes in the same country can and do use different ones --
#     which is exactly why "country preset" alone is not enough and CUSTOM always
#     stays available.
#
# So a preset is a starting point, never an authority. The one number that decides
# whether you hear anything is what your neighbours actually run: ask a local node
# (`meshcli -d <node> get radio` prints freq,bw,sf,cr) and trust that over this table.
#
# Params are stored and displayed in the same "freq,bw,sf,cr" order the MeshCore CLI
# uses, so a value read off a node can be pasted straight into the custom fields.

CUSTOM_ID = "custom"

# freq   MHz
# bw     kHz
# sf     spreading factor, 5-12
# cr     coding rate denominator, 5-8 (5 = 4/5 ... 8 = 4/8)
# max_power  dBm at the chip, before any PA stage
PRESETS = (
    {
        "id": "eu868",
        "label": "EU 868 (MeshCore default)",
        "freq": 869.525, "bw": 250.0, "sf": 11, "cr": 5,
        "max_power": 22,
        "note": "MeshCore's shipped EU default. Use this if your neighbours "
                "never changed their radio settings.",
    },
    {
        "id": "eu868_narrow_be",
        "label": "EU 868 narrow (BE / Fri3d Camp)",
        "freq": 869.618, "bw": 62.5, "sf": 8, "cr": 8,
        "max_power": 22,
        "note": "The Fri3d Camp / Belgian narrow config. This is what the app "
                "shipped hardcoded before presets existed.",
    },
    {
        "id": "eu868_narrow_nl",
        "label": "EU 868 narrow (NL)",
        "freq": 869.618, "bw": 62.5, "sf": 7, "cr": 5,
        "max_power": 22,
        "note": "Same band as the BE narrow config but a different SF/CR. "
                "VERIFY against a local node before trusting it.",
    },
)

DEFAULT_ID = "eu868_narrow_be"      # what the app used before this setting existed

# Bandwidths the SX1262 actually supports, so a typo cannot reach begin().
_BW_VALUES = (7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125.0, 250.0, 500.0)


def all_presets():
    return PRESETS


def get(preset_id):
    """The preset dict for an id, or None (including for CUSTOM_ID)."""
    for p in PRESETS:
        if p["id"] == preset_id:
            return p
    return None


def params(preset_id):
    """The four tunable values for a preset id, or None."""
    p = get(preset_id)
    if p is None:
        return None
    return {"freq": p["freq"], "bw": p["bw"], "sf": p["sf"], "cr": p["cr"]}


def default_params():
    return params(DEFAULT_ID) or params(PRESETS[0]["id"])


def max_power(preset_id, fallback=22):
    p = get(preset_id)
    return p["max_power"] if p else fallback


def match(prm):
    """The id of the preset these params equal, or CUSTOM_ID if none does.

    Lets the UI show "EU 868 narrow (BE)" rather than "custom" when someone has
    typed the preset's own numbers in by hand.
    """
    if not prm:
        return CUSTOM_ID
    for p in PRESETS:
        if (abs(p["freq"] - prm["freq"]) < 0.0005 and abs(p["bw"] - prm["bw"]) < 0.01
                and p["sf"] == prm["sf"] and p["cr"] == prm["cr"]):
            return p["id"]
    return CUSTOM_ID


def label(preset_id):
    p = get(preset_id)
    return p["label"] if p else "Custom"


def describe(prm):
    """'869.618 MHz / 62.5 kHz / SF8 / CR4/8' -- for status lines and buttons."""
    if not prm:
        return "unset"
    return "%g MHz / %g kHz / SF%d / CR4/%d" % (prm["freq"], prm["bw"],
                                                prm["sf"], prm["cr"])


def to_string(prm):
    """'freq,bw,sf,cr' -- the MeshCore CLI's own format, used for storage too."""
    if not prm:
        return ""
    return "%g,%g,%d,%d" % (prm["freq"], prm["bw"], prm["sf"], prm["cr"])


def parse(text):
    """Parse 'freq,bw,sf,cr' back into a params dict. Returns None if malformed.

    Deliberately tolerant of what a person pastes: whitespace anywhere, and the
    'freq=...' style some tools print. Anything it cannot make sense of returns
    None rather than a half-filled dict, so a bad preference falls back to the
    default instead of reaching begin() with one garbage field.
    """
    if not text:
        return None
    parts = [x.strip() for x in str(text).replace("=", ",").split(",")]
    parts = [x for x in parts if x and not x[0].isalpha()]
    if len(parts) != 4:
        return None
    try:
        prm = {"freq": float(parts[0]), "bw": float(parts[1]),
               "sf": int(float(parts[2])), "cr": int(float(parts[3]))}
    except (ValueError, TypeError):
        return None
    return prm if validate(prm)[0] else None


def validate(prm):
    """(ok, error_string). Range-checks before anything reaches the radio.

    A bad value here does not throw -- it makes begin() fail or, worse, succeed
    on a config nothing else on the mesh uses, which looks exactly like a dead
    antenna. Cheaper to reject it at the textarea.
    """
    if not prm:
        return (False, "no radio settings")
    try:
        freq, bw, sf, cr = prm["freq"], prm["bw"], int(prm["sf"]), int(prm["cr"])
    except (KeyError, TypeError, ValueError):
        return (False, "incomplete radio settings")
    # The chip goes wider than this; the antenna and the law do not.
    if not (150.0 <= freq <= 960.0):
        return (False, "frequency %g MHz is outside 150-960 MHz" % freq)
    if not any(abs(bw - b) < 0.01 for b in _BW_VALUES):
        return (False, "bandwidth %g kHz is not an SX1262 bandwidth" % bw)
    if not (5 <= sf <= 12):
        return (False, "spreading factor %d is outside 5-12" % sf)
    if not (5 <= cr <= 8):
        return (False, "coding rate %d is outside 5-8 (4/5 .. 4/8)" % cr)
    return (True, None)
