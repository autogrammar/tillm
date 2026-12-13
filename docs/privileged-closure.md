# Privileged closure canary

Effectful operations are wrapped as:

```text
preflight -> owner approval -> exact command -> verify -> receipt
```

Cotutorial supplies the human gate and `cotutorial.run-receipt/v1`; the
Validator supplies the exact-head merge authority. Neither grants authority by
itself.
