"""Leitura das bases de entrada e exportação dos resultados."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .core import ResultadoSeparacao

EXTENSOES_SUPORTADAS = {".xlsx", ".csv", ".txt"}


def _normalizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    normalizado = df.copy()
    normalizado.columns = [str(coluna).strip() for coluna in normalizado.columns]
    duplicadas = normalizado.columns[normalizado.columns.duplicated()].tolist()
    if duplicadas:
        raise ValueError(
            "A base possui nomes de colunas duplicados após a normalização: "
            + ", ".join(duplicadas)
            + "."
        )
    return normalizado


def carregar_dados(caminho: str | Path) -> pd.DataFrame:
    arquivo = Path(caminho)
    extensao = arquivo.suffix.lower()
    if extensao not in EXTENSOES_SUPORTADAS:
        raise ValueError("Formato não suportado. Use XLSX, CSV ou TXT.")
    if extensao == ".xlsx":
        return _normalizar_colunas(pd.read_excel(arquivo))

    erros: list[Exception] = []
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return _normalizar_colunas(
                pd.read_csv(arquivo, sep=None, engine="python", encoding=encoding)
            )
        except (UnicodeDecodeError, pd.errors.ParserError) as erro:
            erros.append(erro)
    raise ValueError(f"Não foi possível interpretar o arquivo de texto: {erros[-1]}")


def salvar_resultado(caminho: str | Path, resultado: ResultadoSeparacao) -> None:
    destino = Path(caminho)
    if destino.suffix.lower() != ".xlsx":
        destino = destino.with_suffix(".xlsx")
    with pd.ExcelWriter(destino, engine="openpyxl") as writer:
        resultado.publicos.to_excel(writer, sheet_name="publicos_ab", index=False)
        resultado.resumo.to_excel(writer, sheet_name="resumo", index=False)
        resultado.balanco_numerico.to_excel(writer, sheet_name="balanco_numerico", index=False)
