#!/usr/bin/env python3
# Copyright (C) 2023 Checkmk GmbH - License: GNU General Public License v2
# This file is part of Checkmk (https://checkmk.com). It is subject to the terms and
# conditions defined in the file COPYING, which is part of this source code package.

from cmk.graphing.v1 import translations


translation_cisco_meeting_server_bitrate = translations.Translation(
    name="cisco_meeting_server_bitrate",
    check_commands=[translations.PassiveCheck("cisco_meeting_server_bitrate")],
    translations={
        "in": translations.RenameTo("if_in_bps"),
        "out": translations.RenameTo("if_out_bps"),
    },
)
