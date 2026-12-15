"""Data update coordinator for the Bosch Compress integration."""

from __future__ import annotations

import logging
from collections.abc import Callable, Collection, Mapping
from datetime import timedelta
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    BoschApiError,
    BoschAuthenticationError,
    BoschClient,
    BoschConnectionError,
)
from .models import BoschEndpoint
from .topology import CONF_KNOWN_CAPABILITIES

_LOGGER = logging.getLogger(__name__)

ENERGY_RECORDING_PATHS: Final = frozenset(
    {
        "/recordings/heatSources/total/energyMonitoring/compressor",
        "/recordings/heatSources/total/energyMonitoring/eheater",
        "/recordings/heatSources/total/energyMonitoring/outputProduced",
    }
)
CORE_POLL_PATHS: Final = frozenset({"/gateway/uuid"})
DEFAULT_UPDATE_INTERVAL: Final = timedelta(seconds=60)


class BoschDataUpdateCoordinator(DataUpdateCoordinator[dict[str, BoschEndpoint]]):
    """Coordinate discovery, polling, and writes for a Bosch gateway."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: BoschClient,
        *,
        config_entry: ConfigEntry | None = None,
        update_interval: timedelta = DEFAULT_UPDATE_INTERVAL,
        core_paths: Collection[str] = CORE_POLL_PATHS,
    ) -> None:
        """Initialize the Bosch coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Bosch Compress",
            update_interval=update_interval,
            always_update=False,
        )
        self.client = client
        self.discovered_endpoints: dict[str, BoschEndpoint] = {}
        self.endpoint_errors: dict[str, BoschApiError] = {}
        self.supported_energy_recordings: frozenset[str] = frozenset()
        self._core_paths = frozenset(core_paths)
        self._registered_paths: dict[str, int] = {}

    async def _async_setup(self) -> None:
        """Discover regular endpoints and probe optional energy recordings once."""
        self.discovered_endpoints = await self.client.async_discover_endpoints()
        known_recordings: set[str] = set()
        if self.config_entry is not None:
            capabilities = self.config_entry.data.get(CONF_KNOWN_CAPABILITIES)
            if isinstance(capabilities, Mapping):
                stored_recordings = capabilities.get("energy_recordings")
                if isinstance(stored_recordings, list):
                    known_recordings.update(
                        path
                        for path in stored_recordings
                        if isinstance(path, str) and path in ENERGY_RECORDING_PATHS
                    )

        today = dt_util.now().date()
        for path in ENERGY_RECORDING_PATHS:
            try:
                value = await self.client.async_get_daily_energy(path, today)
            except BoschApiError as error:
                _LOGGER.debug(
                    "Bosch energy recording %s is not currently available: %s",
                    path,
                    error,
                )
                if path not in known_recordings:
                    continue
                value = None
            else:
                known_recordings.add(path)
            self.discovered_endpoints[path] = BoschEndpoint(
                path=path,
                value=value,
                value_type="floatValue",
                writable=False,
                unit="kWh",
            )
        self.supported_energy_recordings = frozenset(known_recordings)

    @callback
    def register_path(self, path: str) -> Callable[[], None]:
        """Register an endpoint for polling while an entity is enabled."""
        self._registered_paths[path] = self._registered_paths.get(path, 0) + 1

        @callback
        def unregister() -> None:
            registrations = self._registered_paths.get(path, 0)
            if registrations <= 1:
                self._registered_paths.pop(path, None)
            else:
                self._registered_paths[path] = registrations - 1

        return unregister

    @callback
    def endpoint(self, path: str) -> BoschEndpoint | None:
        """Return the latest endpoint, falling back to discovery metadata."""
        if path in self.endpoint_errors:
            return None
        if self.data is not None and (endpoint := self.data.get(path)) is not None:
            return endpoint
        return self.discovered_endpoints.get(path)

    @callback
    def _poll_paths(self) -> set[str]:
        """Return core paths plus paths used by enabled coordinator entities."""
        context_paths = {
            context
            for context in self.async_contexts()
            if isinstance(context, str) and context.startswith("/")
        }
        return set(self._core_paths) | self._registered_paths.keys() | context_paths

    async def _async_update_data(self) -> dict[str, BoschEndpoint]:
        """Poll active endpoints and remove failed paths until they recover."""
        data = dict(self.data or self.discovered_endpoints)
        errors: dict[str, BoschApiError] = {}
        successful_requests = 0
        today = dt_util.now().date()

        for path in sorted(self._poll_paths()):
            try:
                if path in ENERGY_RECORDING_PATHS:
                    value = await self.client.async_get_daily_energy(path, today)
                    data[path] = BoschEndpoint(
                        path=path,
                        value=value,
                        value_type="floatValue",
                        writable=False,
                        unit="kWh",
                    )
                else:
                    data[path] = await self.client.async_get_endpoint(path)
                successful_requests += 1
            except BoschApiError as error:
                errors[path] = error
                data.pop(path, None)
                _LOGGER.debug("Unable to update Bosch endpoint %s: %s", path, error)

        self.endpoint_errors = errors
        if errors and not successful_requests:
            first_error = next(iter(errors.values()))
            if isinstance(first_error, BoschAuthenticationError):
                raise ConfigEntryAuthFailed from first_error
            if isinstance(first_error, BoschConnectionError):
                raise UpdateFailed(
                    "Unable to update the Bosch gateway"
                ) from first_error
            if len(errors) == len(self._poll_paths()):
                raise UpdateFailed(
                    "No Bosch gateway endpoints could be updated"
                ) from first_error

        return data

    async def async_write(self, path: str, value: Any) -> None:
        """Write an endpoint value and request an immediate coordinated refresh."""
        await self.client.async_put(path, value)
        await self.async_request_refresh()
