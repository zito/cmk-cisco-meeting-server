#!/usr/bin/env python3
# Copyright (C) 2019 Checkmk GmbH - License: GNU General Public License v2
# This file is part of Checkmk (https://checkmk.com). It is subject to the terms and
# conditions defined in the file COPYING, which is part of this source code package.

from collections import defaultdict
from cmk.agent_based.v2 import (
    AgentSection,
    check_levels,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Metric,
    render,
    Result,
    RuleSetType,
    Service,
    State,
    StringTable,
)


_item_map = {
    'audioBitRateOutgoing': ('Audio', 'out'),
    'audioBitRateIncoming': ('Audio', 'in'),
    'videoBitRateOutgoing': ('Video', 'out'),
    'videoBitRateIncoming': ('Video', 'in'),
    }

def parse(string_table: StringTable) -> dict:
    d = defaultdict(dict)
    for k, v in string_table:
        if not k in _item_map:
            continue
        (flow, direction) = _item_map[k]
        try:
            v = int(v)
        except:
            v = None
        d[flow][direction] = v
    return d

agent_section_cisco_meeting_server_bitrate = AgentSection(
    name="cisco_meeting_server_bitrate",
    parse_function=parse,
)


def discovery(section: dict) -> DiscoveryResult:
    yield from [ Service(item=k) for k in section.keys() ]


def check(item: str, section: dict) -> CheckResult:
    if item not in section:
        yield Result(state=State.UNKNOWN, notice=f"missing item in monitoring data")
    else:
        v = section[item]
        for direction in ('in', 'out'):
            yield from check_levels(v[direction],
                metric_name=direction,
                label=direction.title(),
                render_func=render.networkbandwidth,
            )


check_plugin_cms_bitrate = CheckPlugin(
    name='cisco_meeting_server_bitrate',
    service_name="Bitrate %s",
    discovery_function=discovery,
    check_function=check,
)
