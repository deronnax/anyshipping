# DSN and settings

A DSN is a **configuration identifier**, never an HTTP URL:

```text
scheme://account[?mode=test|live]
fake://default
easypost://warehouse?mode=test
ship24://observability?mode=live
```

- `scheme`: registered backend name, case-insensitive and normalized to lowercase.
- `account`: an alias for one provider account, case-sensitive, matching `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}`.
- `mode` is the only query key; it is case-sensitive and defaults to `test`. `live` also requires
  `allow_live=True`. A conflicting `OPTIONS["mode"]` fails closed.
- No percent-decoding is performed. Rejected: `%`, userinfo/credentials, ports or host overrides, paths
  (even a trailing `/`), `;params`, fragments, empty, duplicate or unknown query keys. Error messages never
  echo the DSN.
- Credentials come from `options` (validated per backend, unknown keys rejected, secrets held as
  `SecretStr`) or from a `secret_resolver(scheme, account, field) -> str | None`. Precedence: explicit
  `options` win over the resolver, which wins over schema defaults. Security-relevant keys (`base_url`,
  `host`, `url`, `mode`) cannot be overridden.

```python
ShippingClient.from_dsn("easypost://warehouse?mode=test",
                        options={"api_key": os.environ["EASYPOST_TEST_API_KEY"], "read_timeout": 20})
```

Common HTTP options:
- timeouts: `connect_timeout`, `read_timeout`, `write_timeout`, `pool_timeout`, `total_timeout`;
- `max_read_attempts` (safe reads only);
- `max_response_bytes`.

Each backend's `Settings` class lists the options it accepts: see
[Backends](reference/backends.rst) in the API reference.
