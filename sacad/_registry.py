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

"""Installation discovery using only the Windows registry."""

import winreg
from typing import List


ACAD_VERSION_NAME_MAP = {
    'R18.0': '2010',
    'R18.1': '2011',
    'R18.2': '2012',
    'R19.0': '2013',
    'R19.1': '2014',
    'R20.0': '2015',
    'R20.1': '2016',
    'R21.0': '2017',
    'R22.0': '2018',
    'R23.0': '2019',
    'R23.1': '2020',
    'R24.0': '2021',
    'R24.1': '2022',
    'R24.2': '2023',
    'R24.3': '2024',
}

# GcadApplication coclass IDs from each release's gcax.tlb.
GSTAR_NAME_CLSID_MAP = {
    'GSTAR_2019': '{B778D104-A35A-49A1-AF73-4A526C9D6E2E}',
    'GSTAR_2020': '{C181DC39-8DAB-4068-AE7D-B02B9FD44452}',
    'GSTAR_2021': '{668885FA-A076-4271-8DEC-6C83624F5A8B}',
    'GSTAR_2022': '{01A87E01-94B2-47B3-97B8-92C63F3E5C86}',
    'GSTAR_2023': '{1E517BAA-11BE-4655-9B62-1A7D53772938}',
    'GSTAR_2024': '{E06CA8F7-4554-4993-8460-1127D2513B1E}',
    'GSTAR_2025': '{69BCE549-66EF-41C9-AC0A-968DAD7CDF18}',
    'GSTAR_2026': '{234D0B09-86EC-4740-BAD3-6E005954BFF1}',
    'GSTAR_2027': '{5F40514B-B8A9-45A8-9DD6-485C47F21500}',
}

def available_acad() -> List[str]:
    versions = []

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r'SOFTWARE\Autodesk\AutoCAD') as regkey:
            while True:
                versions.append(winreg.EnumKey(regkey, len(versions)))
    except FileNotFoundError:
        return []
    except OSError as e:
        if e.winerror != 259:  # ERROR_NO_MORE_ITEMS
            raise e

    return [ACAD_VERSION_NAME_MAP[k] for k in ACAD_VERSION_NAME_MAP if
            k in versions]


def available_gstar() -> List[str]:
    versions = []
    for name, clsid in GSTAR_NAME_CLSID_MAP.items():
        server_key = fr'CLSID\{clsid}\LocalServer32'
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, server_key,
                                    access=winreg.KEY_READ | view):
                    versions.append(name)
                break
            except FileNotFoundError:
                continue
    return versions
