"""Django integration (Django 5.2 LTS+; Tasks require Django 6.0+)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from tests.conftest import require_optional

require_optional("django")

import django  # noqa: E402
from django.conf import settings  # noqa: E402

pytestmark = [pytest.mark.unit, pytest.mark.django]

if not settings.configured:
    settings.configure(
        INSTALLED_APPS=["anyshipping.contrib.django"],
        SHIPPING_BACKENDS={"default": {"DSN": "fake://default"}},
        TRACKING_BACKENDS={"default": {"DSN": "fake://default"}},
        TASKS={"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}},
        USE_TZ=True,
    )
    django.setup()

from django.core.checks import run_checks  # noqa: E402
from django.test import override_settings  # noqa: E402

from anyshipping import ConfigurationError, Environment, PurchaseStatus, TrackingRef  # noqa: E402
from anyshipping.contrib.django import get_shipping_client, get_tracking_client  # noqa: E402
from anyshipping.testing.data import domestic_request  # noqa: E402


def _ids(messages: list[object]) -> list[str]:
    return sorted(m.id for m in messages if m.id and m.id.startswith("anyshipping"))  # type: ignore[attr-defined]


def test_default_alias_and_sync_async_usage() -> None:
    with get_shipping_client() as client:
        req = domestic_request()
        quote = client.quote(req).quotes[0]
        assert (
            client.purchase(req, quote, idempotency_key="intent-0001").status
            is PurchaseStatus.PURCHASED
        )


async def test_async_usage() -> None:
    async with get_shipping_client("default") as client:
        assert (await client.aquote(domestic_request())).quotes


def test_override_settings_without_stale_cache() -> None:
    with (
        override_settings(
            SHIPPING_BACKENDS={
                "default": {"DSN": "fake://other", "OPTIONS": {"scenario": "no_rates"}}
            }
        ),
        get_shipping_client() as client,
    ):
        assert client.identity.account == "other"
        assert client.quote(domestic_request()).quotes == ()
    with get_shipping_client() as client:
        assert client.identity.account == "default"


@pytest.mark.parametrize(
    "value",
    [
        None,
        {"default": "fake://default"},
        {"default": {"DSN": "fake://x", "EXTRA": 1}},
        {"default": {"DSN": "fake://x", "OPTIONS": []}},
        {"default": {"DSN": "fake://x", "ALLOW_LIVE": "yes"}},
        {"default": {"DSN": 1}},
        {"default": {"DSN": "fake://x", "QUOTE_MAX_AGE_SECONDS": -1}},
    ],
)
def test_invalid_settings_raise(value: object) -> None:
    with override_settings(SHIPPING_BACKENDS=value), pytest.raises(ConfigurationError):
        get_shipping_client()


def test_unknown_alias_and_options() -> None:
    with pytest.raises(ConfigurationError):
        get_shipping_client("missing")
    with override_settings(
        SHIPPING_BACKENDS={"default": {"DSN": "fake://x", "QUOTE_MAX_AGE_SECONDS": 60}}
    ):
        assert get_shipping_client().backend.config.quote_max_age.total_seconds() == 60  # type: ignore[union-attr]


def test_checks_pass_for_valid_settings() -> None:
    assert _ids(run_checks(tags=["anyshipping"])) == []


def test_checks_report_problems_without_secrets() -> None:
    secret = "sk_live_supersecret"
    bad = {
        "a": "not a dict",
        "b": {"DSN": "fake://x", "OPTIONS": "nope", "ALLOW_LIVE": "yes", "TYPO": 1},
        "c": {"DSN": f"fake://{secret}@x"},
        "d": {"DSN": "unknown://x", "OPTIONS": {"api_key": secret}},
        "e": {"DSN": "fake://x?mode=live"},
    }
    with override_settings(SHIPPING_BACKENDS=bad, TRACKING_BACKENDS=[]):
        messages = run_checks(tags=["anyshipping"])
    assert _ids(messages) == [
        "anyshipping.E001",
        "anyshipping.E002",
        "anyshipping.E002",
        "anyshipping.E003",
        "anyshipping.E004",
        "anyshipping.E006",
        "anyshipping.E007",
        "anyshipping.E008",
    ]
    assert all(secret not in str(m) for m in messages)
    with override_settings(ANYSHIPPING_SHIPPING_ALLOWLIST=["easypost"]):
        assert _ids(run_checks(tags=["anyshipping"])) == ["anyshipping.E004"]


def test_tracking_client() -> None:
    ref = TrackingRef(
        provider="fake", account="default", environment=Environment.TEST, tracking_number="FAKE1"
    )
    with get_tracking_client() as client:
        assert client.get_status(ref).events


@pytest.mark.skipif(django.VERSION < (6, 0), reason="Django Tasks requires Django >= 6.0")
def test_tasks_are_read_only_and_json_roundtrip() -> None:
    from anyshipping.contrib.django import tasks

    ref = TrackingRef(
        provider="fake", account="default", environment=Environment.TEST, tracking_number="FAKE1"
    )
    result = tasks.refresh_tracking.enqueue("default", ref.model_dump(mode="json"))
    assert result.status == "SUCCESSFUL"
    from anyshipping import TrackingSnapshot

    snapshot = TrackingSnapshot.model_validate(result.return_value)
    assert snapshot.ref == ref
    with get_shipping_client() as client:
        req = domestic_request()
        purchase = client.purchase(req, client.quote(req).quotes[0], idempotency_key="intent-0001")
    # A new backend instance does not know the purchase: reconciliation surfaces the provider error.
    failed = tasks.reconcile_purchase.enqueue("default", purchase.ref.model_dump(mode="json"))
    assert failed.status == "FAILED"
    assert not hasattr(tasks, "purchase")


@pytest.mark.skipif(django.VERSION >= (6, 0), reason="only relevant on Django < 6.0")
def test_tasks_module_requires_django_6() -> None:  # pragma: no cover - Django 5.2 job
    from django.core.exceptions import ImproperlyConfigured

    with pytest.raises(ImproperlyConfigured):
        import anyshipping.contrib.django.tasks  # noqa: F401


WEBHOOK_SECRET = "ship24-synthetic-webhook-secret"
SHIP24_TRACKING = {
    "ship24": {
        "DSN": "ship24://observability?mode=live",
        "ALLOW_LIVE": True,
        "OPTIONS": {"api_key": "ship24-synthetic-key", "webhook_secrets": [WEBHOOK_SECRET]},
    },
    "fake": {"DSN": "fake://default"},
}


@pytest.fixture
def webhooks() -> Iterator[None]:
    """Ship24 and fake tracking aliases, served under /hooks/ through the shipped URLconf."""
    require_optional("httpx")
    with override_settings(
        TRACKING_BACKENDS=SHIP24_TRACKING, ROOT_URLCONF="tests.support.django_urls"
    ):
        yield


@pytest.fixture
def received() -> Iterator[list[tuple[object, str, Any]]]:
    """Connect a receiver to ``tracking_update`` for the duration of a test."""
    from anyshipping.contrib.django.signals import tracking_update

    calls: list[tuple[object, str, Any]] = []

    def receiver(sender: object, *, alias: str, update: Any, **kwargs: Any) -> None:
        calls.append((sender, alias, update))

    tracking_update.connect(receiver)
    yield calls
    tracking_update.disconnect(receiver)


def _webhook_body() -> str:
    import json

    from tests.support.http_mock import load_fixture

    return json.dumps(load_fixture("ship24", "webhook_events")["body"])


def _post(url: str, content: str, auth: str | None = None) -> Any:
    from django.test import Client

    extra = {"HTTP_AUTHORIZATION": auth} if auth is not None else {}
    return Client().post(url, content, content_type="application/json", **extra)


@pytest.mark.usefixtures("webhooks")
def test_tracking_webhook_view_authenticates_then_sends_one_signal_per_update(
    received: list[tuple[object, str, Any]],
) -> None:
    from django.test import Client
    from django.urls import resolve, reverse

    from anyshipping import ShipmentStatus
    from anyshipping.contrib.django.views import TrackingWebhookView

    url = reverse("anyshipping:tracking_webhook", kwargs={"alias": "ship24"})
    assert url == "/hooks/tracking/ship24/"
    assert getattr(resolve(url).func, "csrf_exempt", False)
    validation = Client().head(url)  # Ship24 saves the URL only on 200 with no body
    assert (validation.status_code, validation.content) == (200, b"")
    assert Client().get(url).status_code == 405
    assert _post(url, _webhook_body()).status_code == 401
    assert _post(url, _webhook_body(), "Bearer wrong-secret").status_code == 401
    assert _post(url, "{", f"Bearer {WEBHOOK_SECRET}").status_code == 400
    assert received == []
    assert _post(url, _webhook_body(), f"Bearer {WEBHOOK_SECRET}").status_code == 204
    ((sender, alias, update),) = received
    assert (sender, alias) == (TrackingWebhookView, "ship24")
    assert update.status is ShipmentStatus.OUT_FOR_DELIVERY


@pytest.mark.usefixtures("webhooks", "received")
@pytest.mark.parametrize("alias", ["missing", "fake"])
def test_tracking_webhook_view_404_for_unknown_alias_or_backend_without_webhooks(
    alias: str,
) -> None:
    from django.test import Client

    url = f"/hooks/tracking/{alias}/"
    assert Client().head(url).status_code == 404
    assert _post(url, _webhook_body(), f"Bearer {WEBHOOK_SECRET}").status_code == 404


@pytest.mark.usefixtures("webhooks")
def test_tracking_webhook_view_does_not_acknowledge_without_receiver(
    caplog: pytest.LogCaptureFixture,
) -> None:
    url = "/hooks/tracking/ship24/"
    assert _post(url, _webhook_body()).status_code == 401  # authentication still comes first
    with caplog.at_level("ERROR", logger="anyshipping.contrib.django"):
        assert _post(url, _webhook_body(), f"Bearer {WEBHOOK_SECRET}").status_code == 503
    assert "no receiver is connected" in caplog.text
    assert WEBHOOK_SECRET not in caplog.text


@pytest.mark.usefixtures("webhooks")
def test_tracking_webhook_view_lets_receiver_errors_propagate() -> None:
    from anyshipping.contrib.django.signals import tracking_update

    def failing(**kwargs: Any) -> None:
        raise RuntimeError("storage down")

    tracking_update.connect(failing)
    try:
        # The provider gets a 500 and delivers the message again later.
        with pytest.raises(RuntimeError, match="storage down"):
            _post("/hooks/tracking/ship24/", _webhook_body(), f"Bearer {WEBHOOK_SECRET}")
    finally:
        tracking_update.disconnect(failing)


@pytest.mark.usefixtures("webhooks", "received")
def test_tracking_webhook_view_fails_closed_without_webhook_secret() -> None:
    tracking = {"ship24": {**SHIP24_TRACKING["ship24"], "OPTIONS": {"api_key": "k"}}}
    with override_settings(TRACKING_BACKENDS=tracking), pytest.raises(ConfigurationError) as exc:
        _post("/hooks/tracking/ship24/", _webhook_body(), "Bearer anything")
    assert exc.value.code == "webhook_secret_missing"


@pytest.mark.usefixtures("webhooks", "received")
def test_tracking_webhook_view_does_not_hide_invalid_settings_behind_404() -> None:
    from django.test import Client

    with (
        override_settings(TRACKING_BACKENDS={"broken": {"DSN": 1}}),
        pytest.raises(ConfigurationError) as exc,
    ):
        Client().head("/hooks/tracking/broken/")
    assert exc.value.code == "django_settings"
