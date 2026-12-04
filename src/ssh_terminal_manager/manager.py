from __future__ import annotations

import logging

from terminal_manager import (
    DEFAULT_ALLOW_TURN_OFF,
    DEFAULT_COMMAND_TIMEOUT,
    DEFAULT_CONNECT_TIMEOUT,
    DEFAULT_DISCONNECT_MODE,
    DEFAULT_DISCONNECT_MODE_DELAY,
    DEFAULT_TURN_OFF_TIMEOUT,
    DEFAULT_TURN_ON_TIMEOUT,
    Collection,
    Manager,
)
import wakeonlan

from .terminal import SSHTerminal

_LOGGER = logging.getLogger(__name__)


class SSHManager(Manager):
    _terminal: SSHTerminal

    def __init__(
        self,
        terminal: SSHTerminal,
        *,
        name: str | None = None,
        command_timeout: int = DEFAULT_COMMAND_TIMEOUT,
        turn_on_timeout: int = DEFAULT_TURN_ON_TIMEOUT,
        turn_off_timeout: int = DEFAULT_TURN_OFF_TIMEOUT,
        connect_timeout: int = DEFAULT_CONNECT_TIMEOUT,
        allow_turn_off: bool = DEFAULT_ALLOW_TURN_OFF,
        disconnect_mode: bool = DEFAULT_DISCONNECT_MODE,
        disconnect_mode_delay: int = DEFAULT_DISCONNECT_MODE_DELAY,
        mac_address: str | None = None,
        broadcast_ip: str | None = None,
        interface_ip: str | None = None,
        collection: Collection | None = None,
        logger: logging.Logger = _LOGGER,
    ) -> None:
        super().__init__(
            terminal,
            name=name or terminal.host,
            command_timeout=command_timeout,
            turn_on_timeout=turn_on_timeout,
            turn_off_timeout=turn_off_timeout,
            connect_timeout=connect_timeout,
            allow_turn_off=allow_turn_off,
            disconnect_mode=disconnect_mode,
            disconnect_mode_delay=disconnect_mode_delay,
            mac_address=mac_address,
            collection=collection,
            logger=logger,
        )
        self._broadcast_ip = broadcast_ip
        self._interface_ip = interface_ip

    @property
    def broadcast_ip(self) -> str | None:
        """Broadcast address used for Wake on LAN (default: 255.255.255.255)."""
        return self._broadcast_ip

    @property
    def interface_ip(self) -> str | None:
        """Local IP of the interface used to send the Wake on LAN packet."""
        return self._interface_ip

    @property
    def can_turn_on(self) -> bool:
        return not self.state.online and self.mac_address

    async def async_load_host_keys(self) -> None:
        """Load host keys."""
        await self._terminal.async_load_host_keys()

    async def async_turn_on(self) -> None:
        """Turn on by Wake on LAN.

        Return if already online.

        Raises:
            `ValueError`

        """
        if self.state.online:
            return

        if not self.mac_address:
            raise ValueError("No MAC Address set")

        kwargs: dict[str, str] = {}
        if self._broadcast_ip:
            kwargs["ip_address"] = self._broadcast_ip
        if self._interface_ip:
            kwargs["interface"] = self._interface_ip

        wakeonlan.send_magic_packet(self.mac_address, **kwargs)
        self.log(
            f"Magic packet sent to {self.mac_address}"
            + (f" via {self._broadcast_ip}" if self._broadcast_ip else "")
            + (f" from {self._interface_ip}" if self._interface_ip else "")
        )
        self.state.handle_turn_on()
