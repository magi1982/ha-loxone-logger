from logic import codes, lights
from logic.lights import COLOR, DIMMER, RAW, RGB, SWITCH, TW, UNKNOWN, classify, decode, learn, rgb_255


def test_classify():
    assert classify(0) is None
    assert classify(1) == SWITCH
    assert classify(55) == DIMMER
    assert classify(42.5) == DIMMER
    assert classify(100100100) == RGB
    assert classify(50000000) == RGB
    assert classify(201002700) == TW
    assert classify(200002700) == TW
    assert classify(150) == RAW  # red 150 % does not exist
    assert classify(1152932499723150336) == RAW
    assert classify(-5) == RAW


def test_learning_never_goes_back():
    k = UNKNOWN
    for v, want in [(0, UNKNOWN), (1, SWITCH), (0, SWITCH), (40, DIMMER), (1, DIMMER), (100100100, RGB), (60, RGB), (201002700, COLOR)]:
        k = learn(k, v)
        assert k == want, (v, k)


def test_pure_red_ambiguity_is_resolved_later():
    k = learn(UNKNOWN, 100)  # pure red 100 % looks like a dimmer
    assert k == DIMMER
    k = learn(k, 100050)  # red 50 %, green 100 % → certainly rgb
    assert k == RGB
    assert decode(k, 100).rgb == (100, 0, 0)  # now 100 is read as pure red


def test_tw_then_rgb_is_color():
    assert learn(learn(UNKNOWN, 201002700), 100100100) == COLOR


def test_raw_keeps_better_kind():
    assert learn(RGB, 1152932499723150336) == RGB
    assert learn(DIMMER, 1152932499723150336) == RAW


def test_decode():
    assert decode(SWITCH, 1) == lights.LightState(True, 100, None, None)
    assert decode(SWITCH, 0) == lights.LightState(False, 0, None, None)
    assert decode(DIMMER, 37) == lights.LightState(True, 37, None, None)
    assert decode(UNKNOWN, 0).is_on is False
    s = decode(RGB, 47080054)  # blue 47, green 80, red 54
    assert s.rgb == (54, 80, 47) and s.brightness == 80 and s.is_on
    s = decode(TW, 200702700)
    assert (s.brightness, s.kelvin, s.is_on) == (70, 2700, True)
    s = decode(COLOR, 200002700)  # off, 2700 K stays known
    assert (s.is_on, s.brightness, s.kelvin) == (False, 0, 2700)
    assert decode(RGB, 0) == lights.LightState(False, 0, None, None)
    assert decode(RAW, 5).brightness is None
    assert decode(DIMMER, 150).brightness == 100


def test_rgb_255():
    assert rgb_255((100, 50, 0)) == (255, 128, 0)


def test_codes_lookup():
    spec, hint = codes.lookup("Mo")
    assert spec.platform == codes.BINARY and spec.device_class == "motion" and hint is None
    assert codes.lookup("BR")[0].unit == "lx"
    assert codes.lookup("LS.P")[0].device_class == "occupancy"
    assert codes.lookup("Lc") == (codes.CODES["lc"], None)
    assert codes.lookup("Lc.rgb")[1] == "rgb"
    assert codes.lookup("Lc.tw")[1] == "tw"
    assert codes.lookup("Lc.xyz")[1] is None
    unknown, _ = codes.lookup("Zz")
    assert unknown.known is False and unknown.platform == codes.SENSOR
    assert codes.lookup("Zz", "°C")[0].device_class == "temperature"
    assert codes.lookup("Zz", "kWh")[0].state_class == "total_increasing"


def test_is_on():
    assert codes.is_on(1, None) is True
    assert codes.is_on(0.0, None) is False
    assert codes.is_on(None, "Ein") is True
    assert codes.is_on(None, "geschlossen") is False
    assert codes.is_on(None, "maybe") is None


def test_known_code_without_class_takes_the_unit():
    spec, _ = codes.lookup("AI", "°C")
    assert spec.device_class == "temperature"
    assert codes.lookup("Br", "W")[0].device_class == "illuminance"  # a code with its own class wins
    assert codes.lookup("Mo", "°C")[0].platform == codes.BINARY
