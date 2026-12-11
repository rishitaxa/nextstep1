"""Connector registry."""
from app.connectors.greenhouse import GreenhouseConnector
from app.connectors.lever import LeverConnector
from app.connectors.ashby import AshbyConnector
from app.connectors.smartrecruiters import SmartRecruitersConnector
from app.connectors.workday import WorkdayConnector
from app.connectors.feed import FeedConnector
from app.connectors.indeed_partner import IndeedPartnerConnector
from app.connectors.unstop_partner import UnstopPartnerConnector

CONNECTOR_REGISTRY = {
    "GreenhouseConnector": GreenhouseConnector,
    "LeverConnector": LeverConnector,
    "AshbyConnector": AshbyConnector,
    "SmartRecruitersConnector": SmartRecruitersConnector,
    "WorkdayConnector": WorkdayConnector,
    "FeedConnector": FeedConnector,
    "IndeedPartnerConnector": IndeedPartnerConnector,
    "UnstopPartnerConnector": UnstopPartnerConnector,
}

AVAILABLE_CONNECTORS = {
    "GreenhouseConnector": {"description": "Greenhouse job boards", "ready": True},
    "LeverConnector": {"description": "Lever job boards", "ready": True},
    "AshbyConnector": {"description": "Ashby job boards", "ready": True},
    "SmartRecruitersConnector": {"description": "SmartRecruiters job boards", "ready": True},
    "WorkdayConnector": {"description": "Workday job boards (requires ToS review)", "ready": True},
    "FeedConnector": {"description": "Generic RSS/Atom/JSON feeds", "ready": True},
    "IndeedPartnerConnector": {"description": "Indeed Partner API (requires agreement)", "ready": False},
    "UnstopPartnerConnector": {"description": "Unstop Partner API (requires agreement)", "ready": False},
}


def get_connector_class(connector_class: str):
    """Get connector class by name."""
    return CONNECTOR_REGISTRY.get(connector_class)


def create_connector(connector_class: str, config: Dict[str, Any], company_name: str = None):
    """Create connector instance."""
    cls = get_connector_class(connector_class)
    if not cls:
        raise ValueError(f"Unknown connector class: {connector_class}")
    return cls(config, company_name)