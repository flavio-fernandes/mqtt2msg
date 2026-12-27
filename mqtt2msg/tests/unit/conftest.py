import asyncio
import json

import pytest
import yaml

from mqtt2msg.config import Cfg
from mqtt2msg.jobs import JobMqttMsg, RunState
from mqtt2msg.topic_state import TopicState


class Mqtt2Msg:
    """Runs the real jobs, in the same order as main does, without a broker"""

    def __init__(self, topics_yaml):
        self.run_state = RunState()
        for topic, attrs in yaml.safe_load(topics_yaml).items():
            self.run_state.states[topic] = TopicState.from_config(topic, attrs)

    def run(self, job):
        """Handle job and everything it triggers. Return what got published"""
        return asyncio.run(self._run(job))

    async def _run(self, job):
        events_q, mqtt_send_q = asyncio.Queue(), asyncio.Queue()
        await events_q.put(job)
        while not events_q.empty():
            job = await events_q.get()
            await job.handle_job(self.run_state, events_q, mqtt_send_q)
        return [mqtt_send_q.get_nowait() for _ in range(mqtt_send_q.qsize())]

    def receive(self, topic, payload):
        return self.run(JobMqttMsg(topic, payload))

    def is_on(self, topic):
        return topic in [qprio.topic for qprio in self.run_state.enqueued]


@pytest.fixture
def mqtt2msg(monkeypatch):
    monkeypatch.setattr(Cfg, "_info", None)
    Cfg._parse_raw_cfg({"mqtt": {}, "topics": {}})
    return Mqtt2Msg


def started(topic, msg):
    return "/msg/start", json.dumps({"topic": topic, "msg": msg})


def stopped(topic, msg):
    return "/msg/stop", json.dumps({"topic": topic, "msg": msg})
