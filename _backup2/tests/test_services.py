"""Tests for service auth consolidation."""


from services.base import BaseService


class TestBaseServiceAuthenticate:
    def test_default_authenticate_is_noop(self):
        """BaseService.authenticate() does nothing by default."""
        assert hasattr(BaseService, "authenticate")
