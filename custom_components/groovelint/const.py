"""Constants for the groovelint integration."""

import logging
from datetime import timedelta

DOMAIN = "groovelint"
LOGGER = logging.getLogger(__package__)

# While groovelint is scanning or changing files, its progress is interesting
INTERVAL_IDLE = timedelta(seconds=60)
INTERVAL_BUSY = timedelta(seconds=10)
# The statistics look at every file, and only change after a scan
INTERVAL_STATISTICS = timedelta(hours=1)

CONF_APP = "app"  # slug of the app, if groovelint runs as one
