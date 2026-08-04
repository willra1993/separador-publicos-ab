from pathlib import Path

import pandas as pd

from separador_publicos_ab.core import ConfiguracaoSeparacao, separar_publicos
from separador_publicos_ab.io import carregar_dados, salvar_resultado


def test_carrega_csv_com_ponto_e_virgula(tmp_path: Path) -> None:
    caminho = tmp_path / "entrada.csv"
    caminho.write_text("id;valor\n1;10\n2;20\n", encoding="utf-8")

    resultado = carregar_dados(caminho)

    assert resultado.to_dict("records") == [{"id": 1, "valor": 10}, {"id": 2, "valor": 20}]


def test_exporta_tres_abas(tmp_path: Path) -> None:
    base = pd.DataFrame({"id": [1, 2, 3, 4], "valor": [10, 20, 30, 40]})
    resultado = separar_publicos(
        base,
        ConfiguracaoSeparacao(colunas_chave=["id"], colunas_similaridade=["valor"]),
    )
    destino = tmp_path / "saida.xlsx"

    salvar_resultado(destino, resultado)

    assert pd.ExcelFile(destino).sheet_names == ["publicos_ab", "resumo", "balanco_numerico"]
