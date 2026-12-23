"""Adquisición de datos por municipio (docs/20). Una fuente = un módulo en `app/adquisicion/fuentes/` con el contrato de `base.Fuente`.

Flujo (`ejecutar.correr`): descargar (si no hay crudo) → normalizar (recorte y criterios del municipio.yaml) → validar → escribir
en real/<dataset>/ con su FUENTE.json y actualizar el manifiesto. Si validar falla, NO se escribe nada.
"""
