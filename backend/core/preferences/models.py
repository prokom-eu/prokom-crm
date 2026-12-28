from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q

from core.dataclass.fields import internal

NARROWEST_MENU = 280
WIDEST_MENU = 520


class Preferences(models.Model):
    """How one person likes to see the panel. No row means the usual look (docs/17 §3)."""

    class Theme(models.TextChoices):
        LIGHT = "light"
        DARK = "dark"
        SYSTEM = "system"

    class Palette(models.TextChoices):
        FOREST = "forest"
        OCEAN = "ocean"
        DUSK = "dusk"
        AMBER = "amber"
        GRAPHITE = "graphite"
        NORTH = "north"

    class TextSize(models.TextChoices):
        NORMAL = "normal"
        LARGER = "larger"
        LARGEST = "largest"

    user = internal(
        models.OneToOneField(
            settings.AUTH_USER_MODEL, primary_key=True, on_delete=models.CASCADE, related_name="+"
        )
    )
    theme = internal(models.CharField(max_length=20, choices=Theme, default=Theme.SYSTEM))
    palette = internal(models.CharField(max_length=20, choices=Palette, default=Palette.FOREST))
    text_size = internal(models.CharField(max_length=20, choices=TextSize, default=TextSize.NORMAL))
    menu_width = internal(models.PositiveSmallIntegerField(default=340))
    menu_collapsed = internal(models.BooleanField(default=False))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(menu_width__range=(NARROWEST_MENU, WIDEST_MENU)),
                name="preferences_menu_fits_the_screen",
            )
        ]
