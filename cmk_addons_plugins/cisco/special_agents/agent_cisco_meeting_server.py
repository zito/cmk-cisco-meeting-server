#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (C) 2019 tribe29 GmbH - License: GNU General Public License v2
# This file is part of Checkmk (https://checkmk.com). It is subject to the terms and
# conditions defined in the file COPYING, which is part of this source code package.
"""Check_MK Cisco Meeting Server Special Agent"""

# Based heavily on agent_vsphere.py :-)
# https://ciscocms.docs.apiary.io/#introduction/accessing-the-api

import argparse
import re
import socket
import sys

import requests
from requests.auth import HTTPBasicAuth

import urllib3  # type: ignore[import]
import xml.etree.ElementTree as ET

import cmk.utils.password_store
import cmk.utils.paths



# .
#   .--args----------------------------------------------------------------.
#   |                                                                      |
#   |                          __ _ _ __ __ _ ___                          |
#   |                         / _` | '__/ _` / __|                         |
#   |                        | (_| | | | (_| \__ \                         |
#   |                         \__,_|_|  \__, |___/                         |
#   |                                   |___/                              |
#   '----------------------------------------------------------------------'


def parse_arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)

    # flags
    parser.add_argument(
        "--debug", action="store_true", help="""Debug mode: let Python exceptions come through""")
    parser.add_argument(
        "--no-cert-check", action="store_true",
        help="""Disables the checking of the servers ssl certificate""")

    parser.add_argument(
        "-t",
        "--timeout",
        type=int,
        default=60,
        help="""Set the network timeout to CMS to SECS seconds. The timeout is not only
        applied to the connection, but also to each individual subquery.""")
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=8443,
        help="""Alternative port number (default is 8443 for the https connection).""")

    # optional arguments (from a coding point of view - should some of them be mandatory?)
    parser.add_argument("-u", "--user", default=None, help="""Username for login""")
    parser.add_argument("-s", "--secret", default=None, help="""Password for login""")

    # positional arguments
    parser.add_argument("host_address",
                        metavar="HOST",
                        help="""Host name or IP address of Cisco UCM Control Center Services""")

    return parser.parse_args(argv)


#.
#   .--Connection----------------------------------------------------------.
#   |             ____                       _   _                         |
#   |            / ___|___  _ __  _ __   ___| |_(_) ___  _ __              |
#   |           | |   / _ \| '_ \| '_ \ / _ \ __| |/ _ \| '_ \             |
#   |           | |__| (_) | | | | | | |  __/ |_| | (_) | | | |            |
#   |            \____\___/|_| |_|_| |_|\___|\__|_|\___/|_| |_|            |
#   |                                                                      |
#   '----------------------------------------------------------------------'


class CMSUnauthorized(RuntimeError):
    """ 401 Unauthorized """
    pass

class CMSForbidden(RuntimeError):
    """ 403 Forbidden """
    pass

class CMSUndecoded(RuntimeError):
    """ XXX Undecoded """
    pass


class CMSSession(requests.Session):
    """Encapsulates the Sessions with the CMS system"""

    def __init__(self, address, port, no_cert_check=False, user=None, secret=None):
        super(CMSSession, self).__init__()
        if no_cert_check:
            # Watch out: we must provide the verify keyword to every individual request call!
            # Else it will be overwritten by the REQUESTS_CA_BUNDLE env variable
            self.verify = False
            urllib3.disable_warnings(category=urllib3.exceptions.InsecureRequestWarning)

        self._cms_status_url = "https://%s:%s/api/v1/system/status" % (address, port)
        if user is not None and secret is not None:
            self.auth = HTTPBasicAuth(user, secret)

    def get_cms_status(self):
        return super(CMSSession, self).get(self._cms_status_url, verify=self.verify)


class CMSConnection:

    def __init__(self, address, port, opt):
        super(CMSConnection, self).__init__()
        self._session = CMSSession(address, port, opt.no_cert_check, opt.user, opt.secret)

    def query_status(self, **kwargs):
        response = self._session.get_cms_status()
        if response.status_code == 200:
            return response.text
        if response.status_code == 401:
            raise CMSUnauthorized("401 Unauthorized")
        if response.status_code == 403:
            raise CMSForbidden("403 Forbidden")
        raise CMSUndecoded(f"{response.status_code} Undecoded status code")


#.
#   .--unsorted------------------------------------------------------------.
#   |                                       _           _                  |
#   |            _   _ _ __  ___  ___  _ __| |_ ___  __| |                 |
#   |           | | | | '_ \/ __|/ _ \| '__| __/ _ \/ _` |                 |
#   |           | |_| | | | \__ \ (_) | |  | ||  __/ (_| |                 |
#   |            \__,_|_| |_|___/\___/|_|   \__\___|\__,_|                 |
#   |                                                                      |
#   '----------------------------------------------------------------------'


def fetch_data(con, opt):
    output = []
    response = con.query_status()
    root = ET.fromstring(response)
    data = {child.tag: child.text for child in root}
    if 'uptimeSeconds' in data:
        output.append("<<<uptime>>>")
        output.append(data['uptimeSeconds'])
    if 'softwareVersion' in data:
        output.append("<<<cisco_meeting_server_ver>>>")
        output.append(data['softwareVersion'])
    output.append("<<<cisco_meeting_server_call_legs>>>")
    for k, v in data.items():
        if k.startswith('callLegs'):
            output.append(f"{k}\t{v}")
    output.append("<<<cisco_meeting_server_bitrate>>>")
    for k, v in data.items():
        if k.find('BitRate') >= 0:
            output.append(f"{k}\t{v}")
    return output


#.
#   .--Main----------------------------------------------------------------.
#   |                        __  __       _                                |
#   |                       |  \/  | __ _(_)_ __                           |
#   |                       | |\/| |/ _` | | '_ \                          |
#   |                       | |  | | (_| | | | | |                         |
#   |                       |_|  |_|\__,_|_|_| |_|                         |
#   |                                                                      |
#   '----------------------------------------------------------------------'


def main(argv=None):
    if argv is None:
        cmk.utils.password_store.replace_passwords()
        argv = sys.argv[1:]

    opt = parse_arguments(argv)

    socket.setdefaulttimeout(opt.timeout)
    try:
        con = CMSConnection(opt.host_address, opt.port, opt)
        output = fetch_data(con, opt)

    except Exception as exc:
        if opt.debug:
            raise
        sys.stderr.write("%s\n" % exc)
        return 1

    sys.stdout.writelines("%s\n" % line for line in output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
