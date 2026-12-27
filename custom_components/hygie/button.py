"""Write a report now."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HygieConfigEntry
from .entity import HygieEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: HygieConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the button."""
    async_add_entities([ReportButton(entry.runtime_data, "generate_report")])


class ReportButton(HygieEntity, ButtonEntity):
    """Ask the AI for a report."""

    async def async_press(self) -> None:
        await self.coordinator.async_generate_now()
