#!/usr/bin/env python3
# Copyright (C) 2019 Checkmk GmbH - License: GNU General Public License v2
# This file is part of Checkmk (https://checkmk.com). It is subject to the terms and
# conditions defined in the file COPYING, which is part of this source code package.
from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Result,
    Service,
    State,
    StringTable,
)


def parse(string_table: StringTable) -> str | None:
    try:
        return string_table[0][0]
    except:
        return None

agent_section_cisco_meeting_server = AgentSection(
    name="cisco_meeting_server_ver",
    parse_function=parse,
)


def discovery(section: str | None) -> DiscoveryResult:
    if section is not None:
        yield Service()

def check(section: str | None) -> CheckResult:
    if section is None:
        yield Result(state=State.UNKNOWN, notice=f"software version unknown")
    yield Result(state=State.OK, summary=f"Software Version: {section}")

check_plugin_cisco_meeting_server_ver = CheckPlugin(
    name="cisco_meeting_server_ver",
    service_name="Software Version",
    discovery_function=discovery,
    check_function=check,
)
