import pytest

from mqtt2msg.jobs import JobRefreshPublish
from mqtt2msg.tests.unit.conftest import started, stopped

EV = """
/ev:
    msg: 'EV {{payload}} %'
    priority: 119
    expiration: 660
    'on': '<not-off>'
    'off': ['off', null, '']
"""
DOOR = """
/door:
    msg: 'door'
    priority: 98
"""


def test_payload_from_start_to_stop(mqtt2msg):
    app = mqtt2msg(EV)
    assert app.receive("/ev", "41") == [started("/ev", "EV 41 %"), ("/msg", "EV 41 %")]
    # an update is published right away
    assert app.receive("/ev", "42") == [("/msg", "EV 42 %")]
    assert app.run(JobRefreshPublish()) == [("/msg", "EV 42 %")]
    # the payload that turns it off is not part of the message
    assert app.receive("/ev", "off") == [stopped("/ev", "EV 42 %"), ("/msg", None)]
    assert app.receive("/ev", "43") == [started("/ev", "EV 43 %"), ("/msg", "EV 43 %")]


def test_payload_updated_while_queued(mqtt2msg):
    app = mqtt2msg(EV + DOOR)
    assert app.receive("/door", "on")[-1] == ("/msg", "door")
    assert app.receive("/ev", "41") == [started("/ev", "EV 41 %")]
    assert app.receive("/ev", "42") == []
    assert app.receive("/door", "off")[-1] == ("/msg", "EV 42 %")


def test_payload_ignored_by_time_restriction_is_not_used(mqtt2msg):
    app = mqtt2msg(EV)
    app.receive("/ev", "41")
    restricted = mqtt2msg("/t: {on_disabled_after: '12:00 am'}")
    state = app.run_state.states["/ev"]
    state.on_disabled_after = restricted.run_state.states["/t"].on_disabled_after
    assert app.receive("/ev", "42") == []
    assert app.run(JobRefreshPublish()) == [("/msg", "EV 41 %")]


@pytest.mark.parametrize(
    "msg, expected",
    [
        ("no marker", "no marker"),
        ("{{payload}}", "7"),
        ("{{ payload }}", "7"),
        ("{{payload}} of {{payload}}", "7 of 7"),
        ("{payload} {{other}}", "{payload} {{other}}"),
    ],
)
def test_marker(mqtt2msg, msg, expected):
    app = mqtt2msg(f"/t: {{msg: '{msg}', on_high_water: 5}}")
    assert app.receive("/t", "7")[-1] == ("/msg", expected)


@pytest.mark.parametrize("payload", [r"a\1\g<0>\n", "{{payload}}", "%s {0}"])
def test_payload_is_used_as_is(mqtt2msg, payload):
    app = mqtt2msg("/t: {msg: 'got {{payload}}', 'on': '<not-off>'}")
    assert app.receive("/t", payload)[-1] == ("/msg", f"got {payload}")


def test_msg_that_is_not_text(mqtt2msg):
    app = mqtt2msg("/t: {msg: 123}")
    assert app.receive("/t", "on")[-1] == ("/msg", 123)


def test_msg_defaults_to_topic(mqtt2msg):
    app = mqtt2msg("/t: {expiration: 9}")
    assert app.receive("/t", "on")[-1] == ("/msg", "/t")
