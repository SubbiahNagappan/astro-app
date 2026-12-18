from datetime import date as Date, time as Time
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

# Keep in sync with app.engine.AYANAMSAS (checked by a test).
Ayanamsa = Literal["LAHIRI", "RAMAN", "KP", "YUKTESHWAR"]


class Location(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(description="IANA zone, e.g. Asia/Kolkata")
    place_name: str = ""


class BirthInput(Location):
    name: str = ""
    gender: Optional[Literal["male", "female"]] = None
    date: Date
    time: Time
    ayanamsa: Ayanamsa = "LAHIRI"


class PlanetPosition(BaseModel):
    name: str
    planet_index: int = -1  # 0 = Sun .. 8 = Ketu; -1 = Ascendant
    sign: str
    sign_index: int  # 0 = Aries
    degree: float    # degrees within the sign
    longitude: float  # sidereal 0..360
    nakshatra: str
    nakshatra_index: int  # 1..27
    pada: int
    house: int  # whole-sign house from lagna, 1..12
    retrograde: bool = False


class DashaPeriod(BaseModel):
    lord: str
    lord_index: int  # 0 = Sun .. 8 = Ketu
    start: str
    end: str
    antardashas: list["DashaPeriod"] = []


class Manglik(BaseModel):
    is_manglik: bool
    cancelled: bool
    code: Literal["none", "cancelled", "active"]
    note: str


class NamedIndex(BaseModel):
    name: str
    number: int  # 1-based (tithi 1..30, yoga 1..27, karana 1..60)


class BirthDetails(BaseModel):
    """Summary of the birth moment: who, where, and the Panchang elements prevailing at the birth instant."""
    name: str
    gender: Optional[Literal["male", "female"]]
    date: Date
    time: Time
    place_name: str
    latitude: float
    longitude: float
    timezone: str
    lagna: str
    lagna_index: int       # 0 = Aries
    rasi: str              # Moon sign
    rasi_index: int
    nakshatra: str         # Moon nakshatra (janma nakshatra)
    nakshatra_index: int   # 1..27
    pada: int
    weekday: str           # civil day, midnight to midnight
    weekday_index: int     # 0 = Sunday
    vedic_weekday: str     # vaara, sunrise to sunrise (differs when born before sunrise)
    vedic_weekday_index: int
    paksha: str
    paksha_index: int      # 0 = Shukla, 1 = Krishna
    tithi: NamedIndex
    yoga: NamedIndex
    karana: NamedIndex
    sunrise: str           # local HH:MM:SS on the birth date
    sunset: str


class ChartResponse(BaseModel):
    birth_details: BirthDetails
    ayanamsa: Ayanamsa
    ayanamsa_degrees: float  # ayanamsa value at the birth instant
    utc_offset: float
    ascendant: PlanetPosition
    planets: list[PlanetPosition]
    rasi: list[list[str]]      # 12 signs (Aries..Pisces), occupants; "Asc" marks lagna
    navamsa: list[list[str]]
    navamsa_ascendant_sign: int
    dasha_balance: str
    dasha_balance_ymd: list[int]  # [years, months, days]
    current_dasha: str
    current_dasha_indexes: list[int]  # [maha lord, antara lord], empty if unknown
    dashas: list[DashaPeriod]
    manglik: Manglik


class TimedElement(BaseModel):
    name: str
    number: int
    ends_at: Optional[str] = None  # local ISO datetime; None if it lasts past the next sunrise window


class PanchangResponse(BaseModel):
    date: Date
    place_name: str
    utc_offset: float
    vaara: str
    vaara_index: int   # 0 = Sunday
    paksha: str
    paksha_index: int  # 0 = Shukla, 1 = Krishna
    tithi: list[TimedElement]
    nakshatra: list[TimedElement]
    yoga: list[TimedElement]
    karana: list[TimedElement]
    sunrise: str
    sunset: str
    moonrise: Optional[str]
    moonset: Optional[str]
    rahu_kalam: list[str]
    yamagandam: list[str]
    gulikai: list[str]
    abhijit_muhurta: list[str]


class MatchPerson(BaseModel):
    """Either full birth details, or just the moon nakshatra (1..27) and pada (1..4)."""
    birth: Optional[BirthInput] = None
    nakshatra: Optional[int] = Field(default=None, ge=1, le=27)
    pada: Optional[int] = Field(default=None, ge=1, le=4)

    @model_validator(mode="after")
    def _need_one(self):
        if self.birth is None and (self.nakshatra is None or self.pada is None):
            raise ValueError("give birth details, or nakshatra and pada")
        return self


class MatchInput(BaseModel):
    boy: MatchPerson
    girl: MatchPerson
    method: Literal["ashtakoota", "porutham", "both"] = "both"


class KootaScore(BaseModel):
    code: str
    name: str
    score: float
    max: float


class PoruthamResult(BaseModel):
    code: str
    name: str
    matched: bool


class PersonStar(BaseModel):
    nakshatra: str
    nakshatra_index: int  # 1..27
    pada: int
    rasi: str
    rasi_index: int  # 0 = Aries
    manglik: Optional[Manglik] = None


class MatchResponse(BaseModel):
    boy: PersonStar
    girl: PersonStar
    ashtakoota: Optional[dict] = None   # {kootas: [KootaScore], total, max, verdict, verdict_code, doshas, dosha_codes}
    porutham: Optional[dict] = None     # {poruthams: [PoruthamResult], matched, total, minimum_met, verdict, verdict_code}
    manglik_note: Optional[str] = None
    manglik_note_code: Optional[Literal["match", "mismatch"]] = None
