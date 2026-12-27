"""The AI switch. Off until the user turns it on."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HygieConfigEntry
from .entity import HygieEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: HygieConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the switch."""
    async_add_entities([AiSwitch(entry.runtime_data, "ai")])


class AiSwitch(HygieEntity, SwitchEntity):
    """Allow or forbid sending data to the AI."""

    @property
    def is_on(self) -> bool:
        return self.coordinator.ai_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.set_ai_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.set_ai_enabled(False)
