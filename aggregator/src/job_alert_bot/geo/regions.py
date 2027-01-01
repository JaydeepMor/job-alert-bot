"""Target countries, region expansion and name aliases."""

from __future__ import annotations

from .data_loader import geo_data

EU_COUNTRIES: frozenset[str] = frozenset("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
"""The 27 EU member states."""

TARGET_COUNTRIES: frozenset[str] = frozenset({"IN", "US", "GB", "NZ", "AE", "RU"} | EU_COUNTRIES)
"""Countries the site covers: India, USA, UK, New Zealand, UAE, Russia and the EU (incl. Germany)."""

# What a remote region means for the country filter. A "Remote - EMEA" job is
# shown to people filtering for any of these countries.
REGION_COUNTRIES: dict[str, frozenset[str]] = {
    "worldwide": TARGET_COUNTRIES,
    "emea": frozenset(EU_COUNTRIES | {"GB", "AE"}),
    "europe": frozenset(EU_COUNTRIES | {"GB"}),
    "eu": EU_COUNTRIES,
    "dach": frozenset({"DE", "AT"}),
    "nordics": frozenset({"DK", "FI", "SE"}),
    "benelux": frozenset({"BE", "NL", "LU"}),
    "apac": frozenset({"IN", "NZ"}),
    "asia": frozenset({"IN", "AE"}),
    "middle_east": frozenset({"AE"}),
    "gcc": frozenset({"AE"}),
    "oceania": frozenset({"NZ"}),
    "americas": frozenset({"US"}),
    "north_america": frozenset({"US"}),
}

REGION_LABELS: dict[str, str] = {
    "worldwide": "Worldwide",
    "emea": "EMEA",
    "europe": "Europe",
    "eu": "EU",
    "dach": "DACH",
    "nordics": "Nordics",
    "benelux": "Benelux",
    "apac": "APAC",
    "asia": "Asia",
    "middle_east": "Middle East",
    "gcc": "GCC",
    "oceania": "Oceania",
    "americas": "Americas",
    "north_america": "North America",
}

# Phrases (already folded to lowercase ASCII) that name a region.
REGION_ALIASES: dict[str, str] = {
    "worldwide": "worldwide",
    "world wide": "worldwide",
    "anywhere": "worldwide",
    "anywhere in the world": "worldwide",
    "global": "worldwide",
    "globally": "worldwide",
    "international": "worldwide",
    "emea": "emea",
    "europe": "europe",
    "european union": "eu",
    "eu": "eu",
    "eea": "eu",
    "dach": "dach",
    "nordics": "nordics",
    "nordic": "nordics",
    "scandinavia": "nordics",
    "benelux": "benelux",
    "apac": "apac",
    "asia pacific": "apac",
    "asia-pacific": "apac",
    "asia": "asia",
    "middle east": "middle_east",
    "mena": "middle_east",
    "gcc": "gcc",
    "oceania": "oceania",
    "anz": "oceania",
    "americas": "americas",
    "north america": "north_america",
    "na": "north_america",
}

# Extra spellings that GeoNames' primary names do not cover. Values are ISO2 codes.
COUNTRY_ALIASES: dict[str, str] = {
    "usa": "US",
    "us": "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "u.s": "US",
    "united states": "US",
    "united states of america": "US",
    "america": "US",
    "uk": "GB",
    "u.k.": "GB",
    "great britain": "GB",
    "britain": "GB",
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "northern ireland": "GB",
    "united kingdom": "GB",
    "deutschland": "DE",
    "germany": "DE",
    "uae": "AE",
    "u.a.e.": "AE",
    "united arab emirates": "AE",
    "emirates": "AE",
    "russia": "RU",
    "russian federation": "RU",
    "россия": "RU",
    "india": "IN",
    "bharat": "IN",
    "new zealand": "NZ",
    "aotearoa": "NZ",
    "holland": "NL",
    "the netherlands": "NL",
    "nederland": "NL",
    "czechia": "CZ",
    "czech republic": "CZ",
    "österreich": "AT",
    "osterreich": "AT",
    "espana": "ES",
    "españa": "ES",
    "italia": "IT",
    "polska": "PL",
    "sverige": "SE",
    "danmark": "DK",
    "suomi": "FI",
    "eire": "IE",
    "ireland": "IE",
    "republic of ireland": "IE",
    "belgique": "BE",
    "belgie": "BE",
    "portugal": "PT",
    "hellas": "GR",
    "magyarorszag": "HU",
    "south korea": "KR",
    "korea": "KR",
    "hong kong": "HK",
    "turkiye": "TR",
    "türkiye": "TR",
    "vietnam": "VN",
}

# City spellings used in job posts that GeoNames lists under another name.
CITY_ALIASES: dict[str, str] = {
    "bangalore": "bengaluru",
    "bengaluru urban": "bengaluru",
    "gurgaon": "gurugram",
    "bombay": "mumbai",
    "navi mumbai": "mumbai",
    "calcutta": "kolkata",
    "madras": "chennai",
    "trivandrum": "thiruvananthapuram",
    "cochin": "kochi",
    "baroda": "vadodara",
    "new delhi": "delhi",
    "delhi ncr": "delhi",
    "ncr": "delhi",
    "greater noida": "noida",
    "nyc": "new york city",
    "new york": "new york city",
    "manhattan": "new york city",
    "brooklyn": "new york city",
    "sf": "san francisco",
    "bay area": "san francisco",
    "sf bay area": "san francisco",
    "san francisco bay area": "san francisco",
    "silicon valley": "san jose",
    "washington dc": "washington",
    "washington d.c.": "washington",
    "washington, d.c.": "washington",
    "d.c.": "washington",
    "dc": "washington",
    "frankfurt am main": "frankfurt am main",
    "frankfurt": "frankfurt am main",
    "koln": "cologne",
    "nurnberg": "nuremberg",
    "st petersburg": "saint petersburg",
    "st. petersburg": "saint petersburg",
    "spb": "saint petersburg",
    "москва": "moscow",
    "санкт-петербург": "saint petersburg",
    "the hague": "the hague",
    "den haag": "the hague",
    "tel aviv": "tel aviv",
    "tel aviv-yafo": "tel aviv",
    "munchen": "munich",
    "wien": "vienna",
    "praha": "prague",
    "warszawa": "warsaw",
    "krakow": "krakow",
    "lisboa": "lisbon",
    "roma": "rome",
    "milano": "milan",
    "torino": "turin",
    "napoli": "naples",
    "bruxelles": "brussels",
    "brussel": "brussels",
    "kobenhavn": "copenhagen",
    "goteborg": "gothenburg",
    "bucuresti": "bucharest",
    "athina": "athens",
    "hannover": "hanover",
    "frankfurt/main": "frankfurt am main",
}

US_STATE_CODES: frozenset[str] = frozenset(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
    "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR".split()
)


def country_name(code: str) -> str:
    info = geo_data().countries.get(code)
    if code == "GB":
        return "United Kingdom"
    if code == "US":
        return "United States"
    if code == "AE":
        return "United Arab Emirates"
    return info["name"] if info else code
