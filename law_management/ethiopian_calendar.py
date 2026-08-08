from datetime import date

# Integer calendar-conversion parameters from the US Naval Observatory's
# Julian Day Number algorithms for the Gregorian and Ethiopian calendars.
_GREGORIAN = {
	"y": 4716,
	"j": 1401,
	"m": 2,
	"n": 12,
	"r": 4,
	"p": 1461,
	"q": 0,
	"v": 3,
	"u": 5,
	"s": 153,
	"t": 2,
	"w": 2,
	"a": 184,
	"b": 274277,
	"c": -38,
}
_ETHIOPIAN = {
	"y": 4720,
	"j": 124,
	"m": 0,
	"n": 13,
	"r": 4,
	"p": 1461,
	"q": 0,
	"v": 3,
	"u": 1,
	"s": 30,
	"t": 0,
	"w": 0,
}


def is_ethiopian_leap_year(year):
	return int(year) % 4 == 3


def _validate_ethiopian_date(year, month, day):
	year = int(year)
	month = int(month)
	day = int(day)

	if year < 1:
		raise ValueError("Ethiopian year must be positive.")
	if month < 1 or month > 13:
		raise ValueError("Ethiopian month must be between 1 and 13.")

	month_length = 30
	if month == 13:
		month_length = 6 if is_ethiopian_leap_year(year) else 5
	if day < 1 or day > month_length:
		raise ValueError(f"Ethiopian day must be between 1 and {month_length}.")

	return year, month, day


def _calendar_to_jdn(year, month, day, parameters):
	h = month - parameters["m"]
	g = year + parameters["y"] - (parameters["n"] - h) // parameters["n"]
	f = (h - 1 + parameters["n"]) % parameters["n"]
	e = (
		(parameters["p"] * g + parameters["q"]) // parameters["r"]
		+ day
		- 1
		- parameters["j"]
	)
	julian_day = e + (parameters["s"] * f + parameters["t"]) // parameters["u"]

	if parameters is _GREGORIAN:
		julian_day -= (3 * ((g + parameters["a"]) // 100)) // 4 + parameters["c"]

	return julian_day


def _jdn_to_calendar(julian_day, parameters):
	f = julian_day + parameters["j"]
	if parameters is _GREGORIAN:
		f += (
			((4 * julian_day + parameters["b"]) // 146097) * 3
		) // 4 + parameters["c"]

	e = parameters["r"] * f + parameters["v"]
	g = (e % parameters["p"]) // parameters["r"]
	h = parameters["u"] * g + parameters["w"]
	day = (h % parameters["s"]) // parameters["u"] + 1
	month = (h // parameters["s"] + parameters["m"]) % parameters["n"] + 1
	year = (
		e // parameters["p"]
		- parameters["y"]
		+ (parameters["n"] + parameters["m"] - month) // parameters["n"]
	)
	return year, month, day


def gregorian_to_ethiopian(gregorian_date):
	if not isinstance(gregorian_date, date):
		raise TypeError("gregorian_date must be a datetime.date value.")

	julian_day = _calendar_to_jdn(
		gregorian_date.year,
		gregorian_date.month,
		gregorian_date.day,
		_GREGORIAN,
	)
	return _jdn_to_calendar(julian_day, _ETHIOPIAN)


def ethiopian_to_gregorian(year, month, day):
	year, month, day = _validate_ethiopian_date(year, month, day)
	julian_day = _calendar_to_jdn(year, month, day, _ETHIOPIAN)
	gregorian_year, gregorian_month, gregorian_day = _jdn_to_calendar(
		julian_day, _GREGORIAN
	)
	return date(gregorian_year, gregorian_month, gregorian_day)
