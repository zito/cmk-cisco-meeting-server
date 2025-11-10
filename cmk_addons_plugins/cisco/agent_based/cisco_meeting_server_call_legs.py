#!/usr/bin/env python3
# Copyright (C) 2019 Checkmk GmbH - License: GNU General Public License v2
# This file is part of Checkmk (https://checkmk.com). It is subject to the terms and
# conditions defined in the file COPYING, which is part of this source code package.

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Metric,
    Result,
    RuleSetType,
    Service,
    State,
    StringTable,
)


def parse(string_table: StringTable) -> dict:
    d = dict()
    for k, v in string_table:
        if not k.startswith("callLegs"):
            continue
        k = k[8:]
        try:
            v = int(v)
        except:
            v = None
        d[k] = v
    return d

agent_section_cisco_meeting_server_call_legs = AgentSection(
    name="cisco_meeting_server_call_legs",
    parse_function=parse,
)


def discovery(section: dict) -> DiscoveryResult:
    if section.items():
        yield Service()

def check(section: dict) -> CheckResult:
    if 'Active' not in section:
        yield Result(state=State.UNKNOWN, notice=f"missing item in monitoring data")
    for item in ('Active', 'MaxActive', 'Completed'):
        v = section[item]
        yield Result(state=State.OK, summary=f"{item}: {v}")
        if item == 'Active':
            yield Metric(item.lower(), v)


check_plugin_cms_call_legs = CheckPlugin(
    name='cisco_meeting_server_call_legs',
    service_name="Call Legs",
    discovery_function=discovery,
    check_function=check,
)
