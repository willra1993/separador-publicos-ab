"""Separação reprodutível e pareamento de públicos para testes A/B."""

from .core import ConfiguracaoSeparacao, ResultadoSeparacao, separar_publicos

__all__ = ["ConfiguracaoSeparacao", "ResultadoSeparacao", "separar_publicos"]
__version__ = "1.0.0"
