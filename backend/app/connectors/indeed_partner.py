"""Indeed Partner connector (requires partnership agreement)."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import os

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class IndeedPartnerConnector(BaseConnector):
    """Indeed Partner API connector. Requires signed partnership agreement."""
    connector_class = "IndeedPartnerConnector"
    requires_partner_agreement = True

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)

        # Validate partner agreement
        agreement_ref = config.get("agreement_ref")
        secret_env = config.get("secret_env")
        endpoint = config.get("endpoint")

        if not agreement_ref:
            raise ValueError("IndeedPartnerConnector requires 'agreement_ref' in config (partner agreement reference)")
        if not secret_env:
            raise ValueError("IndeedPartnerConnector requires 'secret_env' in config (environment variable name for API secret)")
        if not endpoint:
            raise ValueError("IndeedPartnerConnector requires 'endpoint' in config")

        secret = os.getenv(secret_env)
        if not secret:
            raise ValueError(f"IndeedPartnerConnector: environment variable '{secret_env}' not set")

        self.endpoint = endpoint
        self.agreement_ref = agreement_ref
        self.secret = secret
        self.headers = {
            "Authorization": f"Bearer {self.secret}",
            "User-Agent": "NextStep/1.0 (Job Discovery Platform)",
            "Content-Type": "application/json",
        }

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.endpoint:
            errors.append("Missing endpoint")
        if not self.agreement_ref:
            errors.append("Missing agreement_ref")
        if not self.config.get("secret_env"):
            errors.append("Missing secret_env")
        return errors

    async def fetch(self) -> ConnectorResult:
        """Fetch jobs from Indeed Partner API."""
        # This is a placeholder - actual implementation depends on Indeed's partner API spec
        # The connector refuses to run without proper agreement and credentials
        return ConnectorResult(
            jobs=[],
            errors=["Indeed Partner API not implemented - requires active partnership"],
            raw_responses=[],
        )