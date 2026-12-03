# Copyright (c) 2022 Chin Ako <nadesico19@gmail.com>
# sacad is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan
# PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#          http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.

import os
import winreg

from sacad import config
from sacad._registry import (
    ACAD_VERSION_NAME_MAP, GSTAR_NAME_CLSID_MAP, available_acad, available_gstar,
)
from sacad.constant import (
    GSTAR_2019, GSTAR_2020, GSTAR_2021, GSTAR_2022, GSTAR_2023,
    GSTAR_2024, GSTAR_2025, GSTAR_2026, GSTAR_2027,
)

from typing import Optional

__all__ = [
    'available_acad',
    'available_gstar',
    'acad_progid',
    'gstar_progid',
    'find_dll',
    'is_implemented',
]

ACAD_NAME_PROGID_MAP = {
    '2010': 'AutoCAD.Application.18',
    '2011': 'AutoCAD.Application.18.1',
    '2012': 'AutoCAD.Application.18.2',
    '2013': 'AutoCAD.Application.19',
    '2014': 'AutoCAD.Application.19.1',
    '2015': 'AutoCAD.Application.20',
    '2016': 'AutoCAD.Application.20.1',
    '2017': 'AutoCAD.Application.21',
    '2018': 'AutoCAD.Application.22',
    '2019': 'AutoCAD.Application.23',
    '2020': 'AutoCAD.Application.23.1',
    '2021': 'AutoCAD.Application.24',
    '2022': 'AutoCAD.Application.24.1',
    '2023': 'AutoCAD.Application.24.2',
    '2024': 'AutoCAD.Application.24.3',
}

GSTAR_NAME_PROGID_MAP = {
    name: f'Gcad.Application.{name[-2:]}' for name in GSTAR_NAME_CLSID_MAP
}

GSTAR_DLL_BASE_YEARS = (2027, 2026, 2024, 2019)


def is_implemented(name: str) -> bool:
    return name in ACAD_NAME_PROGID_MAP


def acad_progid(name: str) -> str:
    return ACAD_NAME_PROGID_MAP[name]


def gstar_progid(name: str) -> str:
    progid = GSTAR_NAME_PROGID_MAP[name]
    clsid = GSTAR_NAME_CLSID_MAP[name]
    # Some releases register a different alias for this coclass.
    try:
        registered = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT,
                                       fr'{progid}\CLSID')
    except FileNotFoundError:
        return clsid
    return progid if registered.upper() == clsid else clsid


def find_dll(name: str) -> Optional[str]:
    dllfolder = config.dll_location
    if name in GSTAR_NAME_PROGID_MAP:
        year = int(name[-4:])
        base_year = next(base for base in GSTAR_DLL_BASE_YEARS if base <= year)
        for candidate in range(year, base_year - 1, -1):
            path = os.path.join(dllfolder, f'gstarcad-{candidate}', 'SacadMgd.dll')
            if os.path.isfile(path):
                return path
        return None

    acad_names_desc = list(reversed(ACAD_NAME_PROGID_MAP.keys()))
    if name not in acad_names_desc:
        return

    startidx = acad_names_desc.index(name)
    dllfiles = os.listdir(dllfolder)

    for i in range(startidx, len(acad_names_desc)):
        if acad_names_desc[i] in dllfiles:
            return os.path.join(dllfolder, acad_names_desc[i], 'SacadMgd.dll')
