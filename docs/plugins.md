# Writing a plugin

Third-party backends are discovered through standard entry points:

```toml
# your package's pyproject.toml
[project.entry-points."anyshipping.shipping_backends"]
acme = "acme_shipping.backend:AcmeBackend"
```

Tracking backends register in the `anyshipping.tracking_backends` group the same way.

```python
from typing import ClassVar
from pydantic import SecretStr
from anyshipping import HttpShippingBackend, HttpSettings, Capabilities, Operation, Knowledge
from anyshipping.transport import HttpRequest

class AcmeSettings(HttpSettings):
    api_key: SecretStr

class AcmeBackend(HttpShippingBackend):
    name: ClassVar[str] = "acme"
    base_url: ClassVar[str] = "https://api.acme.example/v1"   # fixed, never configurable
    Settings = AcmeSettings
    capabilities = Capabilities({Operation.QUOTE: Knowledge.SUPPORTED, ...})

    def auth_headers(self): ...
    def quote_flow(self, request):           # written once, runs sync and async
        resp = yield HttpRequest("POST", "/rates", Operation.QUOTE, json_body=..., mutating=False)
        return ...                           # build a QuoteResult
    def purchase_flow(self, request, quote, *, idempotency_key): ...
    def get_purchase_flow(self, ref): ...
```

Sync-only code can subclass `SyncShippingBackend` instead; its `a*` methods are reported as
`AsyncSupport.THREAD_WRAPPER`. Prove conformance in both modes with the reusable suite:

```python
from anyshipping.testing.contracts import ShippingBackendContract, ShippingHarness

class TestAcme(ShippingBackendContract):
    @pytest.fixture
    def harness(self) -> ShippingHarness: ...   # fresh client on deterministic fixtures + call counts
```

The registry validates what it loads:
- names reserved for built-ins can only come from the `anyshipping` distribution;
- duplicate names are rejected;
- the loaded object must be a subclass of the right contract and declare the same `name`.

Hosts can restrict available backends with an allowlist (`Registry("shipping", allowed=[...])`). Plugins
are installed Python code: treat them as trusted dependencies.

The contracts are documented in the [Backends](reference/backends.rst) reference, the conformance suite in
[Testing utilities](reference/testing.rst).
