import pytest

from mqtt2msg.topic_state import TopicState


@pytest.mark.parametrize("payload", ["41", "0", "-1.5", "on", "OFF", "offline", " "])
def test_not_off_turns_on(mqtt2msg, payload):
    app = mqtt2msg("/t: {'on': '<not-off>', 'off': ['off', null, '']}")
    app.receive("/t", payload)
    assert app.is_on("/t")


@pytest.mark.parametrize("payload", ["off", ""])
def test_not_off_turns_off(mqtt2msg, payload):
    app = mqtt2msg("/t: {'on': '<not-off>', 'off': ['off', null, '']}")
    app.receive("/t", payload)
    assert not app.is_on("/t")
    app.receive("/t", "41")
    assert app.is_on("/t")
    app.receive("/t", payload)
    assert not app.is_on("/t")


def test_not_off_with_default_off(mqtt2msg):
    app = mqtt2msg("/t: {'on': '<not-off>'}")
    app.receive("/t", "41")
    assert app.is_on("/t")
    app.receive("/t", "off")
    assert not app.is_on("/t")


def test_not_off_in_a_list(mqtt2msg):
    app = mqtt2msg("/t: {'on': ['yes', '<not-off>']}")
    for payload in "yes", "whatever":
        app.receive("/t", payload)
        assert app.is_on("/t")
        app.receive("/t", "off")
        assert not app.is_on("/t")


def test_not_off_respects_low_water(mqtt2msg):
    app = mqtt2msg("/t: {'on': '<not-off>', off_low_water: 5}")
    app.receive("/t", "5")
    assert app.is_on("/t")
    app.receive("/t", "4.9")
    assert not app.is_on("/t")
    app.receive("/t", "not a number")
    assert app.is_on("/t")


def test_not_off_respects_time_restriction(mqtt2msg):
    app = mqtt2msg("/t: {'on': '<not-off>', on_disabled_after: '12:00 am'}")
    assert app.receive("/t", "41") == []
    assert not app.is_on("/t")


@pytest.mark.parametrize("payload", ["off", "", "41", "ON", "one", " "])
def test_not_on_turns_off(mqtt2msg, payload):
    app = mqtt2msg("/t: {'on': ['on', 'yes'], 'off': '<not-on>'}")
    app.receive("/t", payload)
    assert not app.is_on("/t")
    app.receive("/t", "yes")
    assert app.is_on("/t")
    app.receive("/t", payload)
    assert not app.is_on("/t")


def test_not_on_keeps_on(mqtt2msg):
    app = mqtt2msg("/t: {'on': ['on', 'yes', null], 'off': '<not-on>'}")
    for payload in "on", "yes", "":
        app.receive("/t", payload)
        assert app.is_on("/t")


def test_not_on_with_default_on(mqtt2msg):
    app = mqtt2msg("/t: {'off': '<not-on>'}")
    app.receive("/t", "on")
    assert app.is_on("/t")
    app.receive("/t", "whatever")
    assert not app.is_on("/t")


def test_not_on_in_a_list(mqtt2msg):
    app = mqtt2msg("/t: {'off': ['no', '<not-on>']}")
    for payload in "no", "whatever":
        app.receive("/t", "on")
        assert app.is_on("/t")
        app.receive("/t", payload)
        assert not app.is_on("/t")


def test_not_on_respects_high_water(mqtt2msg):
    app = mqtt2msg("/t: {'off': '<not-on>', on_high_water: 20}")
    app.receive("/t", "20")
    assert app.is_on("/t")
    app.receive("/t", "19.9")
    assert not app.is_on("/t")


def test_not_on_ignores_time_restricted_on(mqtt2msg):
    app = mqtt2msg("/t: {'off': '<not-on>'}")
    app.receive("/t", "on")
    # From here on, 'on' is not accepted. That does not make it an 'off'.
    restricted = TopicState("/t", on_disabled_after="12:00 am")
    app.run_state.states["/t"].on_disabled_after = restricted.on_disabled_after
    assert app.receive("/t", "on") == []
    assert app.is_on("/t")
    app.receive("/t", "whatever")
    assert not app.is_on("/t")


@pytest.mark.parametrize(
    "on, off",
    [
        ("<not-off>", None),
        ("<not-off>", "off"),
        (["<not-off>"], ["off", None, ""]),
        (None, "<not-on>"),
        ("on", "<not-on>"),
        (["on", "yes"], ["<not-on>"]),
    ],
)
def test_one_wildcard_is_accepted(on, off):
    TopicState("/t", on=on, off=off)


@pytest.mark.parametrize(
    "on, off",
    [
        ("<not-off>", "<not-on>"),
        (["<not-off>"], "<not-on>"),
        ("<not-off>", ["<not-on>"]),
        (["yes", "<not-off>"], ["no", "<not-on>"]),
    ],
)
def test_both_wildcards_are_rejected(on, off):
    with pytest.raises(RuntimeError, match="/t: .* can not be used together"):
        TopicState("/t", on=on, off=off)
    # having other ways of turning on and off makes no difference
    with pytest.raises(RuntimeError, match="/t: .* can not be used together"):
        TopicState(
            "/t", on=on, off=off, expiration=9, on_high_water=20, off_low_water=5
        )


@pytest.mark.parametrize(
    "on, off, error",
    [
        ("<not-on>", "off", "<not-on> can only be used in off"),
        (["on", "<not-on>"], "off", "<not-on> can only be used in off"),
        ("on", "<not-off>", "<not-off> can only be used in on"),
        ("on", ["off", "<not-off>"], "<not-off> can only be used in on"),
    ],
)
def test_wildcard_on_the_wrong_side_is_rejected(on, off, error):
    with pytest.raises(RuntimeError, match=error):
        TopicState("/t", on=on, off=off)


def test_unquoted_on_and_off_attributes(mqtt2msg):
    # YAML loads these 2 names as True and False
    app = mqtt2msg("/t: {on: '<not-off>', off: ['off', null, '']}")
    app.receive("/t", "41")
    assert app.is_on("/t")
    app.receive("/t", "off")
    assert not app.is_on("/t")


def test_null_in_a_list_is_the_empty_payload(mqtt2msg):
    app = mqtt2msg("/t: {'off': ['no', null]}")
    app.receive("/t", "on")
    app.receive("/t", "")
    assert not app.is_on("/t")


def test_without_wildcards_only_known_payloads_matter(mqtt2msg):
    app = mqtt2msg("/t: {'on': 'open', 'off': 'closed'}")
    assert app.receive("/t", "whatever") == []
    assert not app.is_on("/t")
    app.receive("/t", "open")
    assert app.is_on("/t")
    for payload in "whatever", "", "off", "41":
        assert app.receive("/t", payload) == []
        assert app.is_on("/t")
    app.receive("/t", "closed")
    assert not app.is_on("/t")
