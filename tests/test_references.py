"""Citation discipline: every source key used in the code must be defined in docs/REFERENCES.md, and no module may import
anything that could place an order, call a web API, or read a key (this package is offline simulation only)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "taste_observer"


def defined_keys():
    text = (ROOT / "docs" / "REFERENCES.md").read_text()
    return set(re.findall(r"^- \*\*([a-z0-9_]+)\*\*", text, re.M))


def used_keys():
    keys = set()
    for p in PKG.glob("*.py"):
        src = p.read_text()
        keys |= set(re.findall(r'Sourced\([^)]*?"([a-z0-9_]+)"', src))
        keys |= set(re.findall(r'Dist\([^)]*?"([a-z0-9_]+)"', src))
        keys |= set(re.findall(r"\b([a-z]+_[a-z0-9_]*(?:19|20)\d\d[a-z0-9_]*|isetbio_[a-z]+|wu_zhao_2020|fstr2023|mixture_2010|pulsation_2021|lazovsky_2025|bartoshuk_2000|fp_pores_1990|sensory_scales_taste|intensity_scales_mix)\b", src))
    return keys


def test_every_cited_key_is_defined():
    missing = {k for k in used_keys() if k not in defined_keys()}
    assert not missing, f"cited but not defined in docs/REFERENCES.md: {sorted(missing)}"


def test_the_references_file_has_a_doi_for_each_entry_that_has_one_and_no_placeholders():
    text = (ROOT / "docs" / "REFERENCES.md").read_text()
    assert "TODO" not in text and "???" not in text
    for key in defined_keys():
        block = re.search(r"^- \*\*%s\*\*.*?(?=^- \*\*|\Z)" % key, text, re.M | re.S).group(0)
        assert re.search(r"doi:10\.\d{4,}/\S+", block), f"{key} has no DOI"


def test_constants_carry_a_source_key_for_every_published_number():
    from taste_observer import constants as c
    keys = defined_keys()
    for d in (c.THRESHOLD_MM, c.EXPONENT, c.MIXTURE_MAX_SUPPRESSION_PCT):
        for v in d.values():
            assert v.ref in keys
    for v in (c.PORE_DENSITY_CM2, c.PAPILLA_DENSITY_CM2, c.PORES_PER_PAPILLA):
        assert v.ref in keys


def test_the_published_ranges_are_consistent_with_their_point_values():
    from taste_observer import constants as c
    for q, (lo, hi) in c.EXPONENT_RANGE.items():
        assert lo <= c.EXPONENT[q].value <= hi
    for d in (c.PORE_DENSITY_CM2, c.PAPILLA_DENSITY_CM2):
        assert d.lo <= d.mean <= d.hi and d.sd > 0 and d.n > 0
    assert "umami" not in c.EXPONENT          # no source found: asking for it must fail, not return a made-up number


def test_package_is_offline_simulation_only():
    banned = re.compile(r"\b(requests|urllib|http\.client|socket|subprocess|os\.system|ccxt|binance)\b|api[_-]?key|secret", re.I)
    for p in PKG.glob("*.py"):
        assert not banned.search(p.read_text()), f"{p.name} references a network, process or credential"
