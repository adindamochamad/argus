"""Central configuration: thresholds, window sizes, environment."""

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


@dataclass(frozen=True)
class Severity:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


# Escalation decision matrix (drift score is a 0–100 percentage).
SEVERITY_BANDS = [
    (15.0, Severity.LOW),
    (35.0, Severity.MEDIUM),
    (60.0, Severity.HIGH),
    (100.0, Severity.CRITICAL),
]

DRIFT_ALERT_THRESHOLD = 35.0  # Drift Detector posts an alert at/above this
ROLLING_WINDOW_SIZE = 20      # canary results per behavioral window

DB_PATH = os.environ.get("ARGUS_DB_PATH", "argus.db")
AIML_API_KEY = os.environ.get("AIML_API_KEY", "")
AIML_BASE_URL = os.environ.get("AIML_BASE_URL", "https://api.aimlapi.com/v1")
BAND_API_KEY = os.environ.get("BAND_API_KEY", "")
BAND_BASE_URL = os.environ.get("BAND_BASE_URL", "")


def classify_severity(score: float) -> str:
    for upper, severity in SEVERITY_BANDS:
        if score <= upper:
            return severity
    return Severity.CRITICAL
