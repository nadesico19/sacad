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

import logging
import threading
import time
import uuid
from asyncio import Future
from contextlib import contextmanager
from typing import Callable, Optional

from sacad import env
from sacad.com import ComAcad
from sacad.constant import ACAD_LATEST
from sacad.error import (
    AcadConnectionError,
    AcadNotFoundError,
    AcadNotSupportedError,
    SessionError,
)
from sacad.io import Requester

__all__ = ['Session']

_logger = logging.getLogger(__name__)


@contextmanager
def _connection_phase(version, phase):
    started = time.monotonic()
    _logger.info('CAD %s %s started', version, phase)
    try:
        yield
    except Exception:
        _logger.info('CAD %s %s failed after %.3f s',
                     version, phase, time.monotonic() - started)
        raise
    else:
        _logger.info('CAD %s %s finished after %.3f s',
                     version, phase, time.monotonic() - started)


class Session:
    def __init__(self, acad_name: str, host: str, port: int):
        self._name = acad_name
        self._is_gstar = acad_name in env.GSTAR_NAME_PROGID_MAP
        self._host = host
        self._port = port
        self._skey = str(uuid.uuid1())

        self._req = Requester()
        self._com: Optional[ComAcad] = None

        self._fut: Optional[Future] = None
        self._fut_lock = threading.Lock()

        self._precheck()

    def open(self, netload=True):
        dllpath = env.find_dll(self._name) if netload else None
        if netload and not dllpath:
            raise AcadNotSupportedError(
                f'SacadMgd.dll for CAD version {self._name} is not found.')

        progid = env.gstar_progid if self._is_gstar else env.acad_progid
        with _connection_phase(self._name, 'COM dispatch'):
            self._com = ComAcad(progid(self._name))
        with _connection_phase(self._name, 'CAD window setup'):
            self._com.show(create_document=self._is_gstar)
        if dllpath:
            with _connection_phase(self._name, 'NETLOAD dispatch'):
                self._com.netload(dllpath)

        def send_connect():
            with _connection_phase(self._name, 'SACAD_CONNECT dispatch'):
                self._com.connect(f'{self._host}:{self._port}', self._skey)

        with _connection_phase(self._name, 'TCP handshake'):
            self._req.open(self._host, self._port, on_listening=send_connect)
        with _connection_phase(self._name, 'plugin ping'):
            self._ensure_connection()

    def reset(self):
        self._req.reset()
        self._com = None

    def close(self):
        self._req.close()
        self._com = None

    def is_alive(self) -> bool:
        if not self._com:
            return False

        try:
            self._ensure_connection()
        except AcadConnectionError:
            return False

        return True

    def db_operation(self, opcmd: str):
        return self._request(opcmd, self._com.dbop)

    def doc_operation(self, opcmd: str):
        return self._request(opcmd, self._com.docop)

    def cancel_request(self):
        with self._fut_lock:
            try:
                if self._fut is not None:
                    self._fut.cancel()
            except:
                pass
            finally:
                self._fut = None

    @property
    def acad_name(self):
        return self._name

    @property
    def com_acad(self):
        return self._com

    def _precheck(self):
        if self._is_gstar:
            if self._name not in env.available_gstar():
                raise AcadNotFoundError(
                    f'GstarCAD version {self._name} is not found in the registry.')
            return

        acad_names = env.available_acad()
        if not acad_names:
            raise AcadNotFoundError(
                'No AutoCAD installation found in the registry.')

        if self._name == ACAD_LATEST:
            self._name = acad_names[-1]

        if not env.is_implemented(self._name):
            raise AcadNotSupportedError(
                f'AutoCAD {self._name} is not supported by sacad.')

        if self._name not in acad_names:
            raise AcadNotFoundError(
                f'AutoCAD {self._name} is not found in the registry.')

    def _request(self, msg: str, cmd: Callable):
        try:
            with self._fut_lock:
                if self._fut is not None:
                    raise SessionError(
                        'Session cannot send request concurrently.')
                self._fut = self._req.request(msg)
            cmd(self._skey)
            return self._fut.result()
        finally:
            with self._fut_lock:
                self._fut = None

    def _ensure_connection(self):
        pong = self._request('ping', self._com.ping)
        assert pong == 'pong'
