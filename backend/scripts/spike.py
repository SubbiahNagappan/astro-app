"""Spike: exercise the PyJHora calls the app will use."""
from jhora import utils, const
from jhora.panchanga import drik
from jhora.horoscope.chart import charts, dosha
from jhora.horoscope.dhasa.graha import vimsottari
from jhora.horoscope.match.compatibility import Ashtakoota

place = drik.Place("Chennai,IN", 13.0878, 80.2785, 5.5, elevation=0)
dob = drik.Date(1996, 12, 7)
tob = (10, 34, 0)
drik.set_ayanamsa_mode("LAHIRI")
jd = utils.julian_day_number(dob, tob)

print("ayanamsa mode:", const._DEFAULT_AYANAMSA_MODE if hasattr(const, "_DEFAULT_AYANAMSA_MODE") else "?")
pp = charts.rasi_chart(jd, place)
print("rasi_chart:", pp)
print("D9:", charts.divisional_chart(jd, place, divisional_chart_factor=9)[:3])
print("retro:", drik.planets_in_retrograde(jd, place))
moon_long = pp[2][1][0] * 30 + pp[2][1][1]
print("moon nak/pada:", drik.nakshatra_pada(moon_long))
bal, dashas = vimsottari.get_dhasa_antardhasa(dob, tob, place, dhasa_level_index=1)
print("vim balance:", bal, "first maha:", dashas[:3])
print("manglik:", dosha.manglik(pp))

today_jd = utils.julian_day_number(drik.Date(2026, 12, 12), (12, 0, 0))
print("sunrise:", drik.sunrise(today_jd, place))
print("sunset:", drik.sunset(today_jd, place))
print("tithi:", drik.tithi(today_jd, place))
print("nakshatra:", drik.nakshatra(today_jd, place))
print("yogam:", drik.yogam(today_jd, place))
print("karana:", drik.karana(today_jd, place))
print("vaara:", drik.vaara(today_jd, place))
print("rahu:", drik.trikalam(today_jd, place, "raahu kaalam"))

a = Ashtakoota(1, 1, 12, 2, method="North")
print("north:", a.compatibility_score())
s = Ashtakoota(1, 1, 12, 2, method=const.CHART_STYLE.SOUTH_INDIAN_REGULAR)
print("south:", s.compatibility_score())
