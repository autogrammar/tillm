# Client registry as data

`tillm.registry.registry_document()` returns the stable
`tillm.client-registry/v1` document with client ids, commands and aliases.

```python
from tillm.registry import registry_document

doc = registry_document()
```

The same bytes ship as `tillm/client-registry.json` in the wheel, so a tool can
consume the registry without importing tillm or duplicating the list.
