# Installation

anyshipping supports Python 3.12 to 3.15.

```bash
pip install anyshipping                # core: fake backends only (depends on pydantic)
pip install "anyshipping[easypost]"    # + httpx for the EasyPost adapter
pip install "anyshipping[ship24]"      # + httpx for Ship24 tracking
pip install "anyshipping[django]"      # Django >= 5.2 integration (Tasks need Django >= 6.0)
pip install "anyshipping[all]"
```

| Extra | Installs | For |
| --- | --- | --- |
| *(none)* | `pydantic` | the core API and the `fake` backends |
| `http` | `httpx` | the HTTP transport, for writing your own HTTP adapter |
| `easypost`, `shippo`, `ship24` | `httpx` | the matching built-in adapter |
| `django` | `django>=5.2` | {doc}`django`; the Django Tasks helpers need Django >= 6.0 |
| `all` | `httpx`, `django` | everything above |

Importing `anyshipping` imports neither Django nor HTTPX, reads no settings and performs no I/O. Adapters are
loaded only when a client is built for them.
