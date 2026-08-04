import numpy as np
import pandas as pd
import pytest

from separador_publicos_ab.core import ConfiguracaoSeparacao, separar_publicos


@pytest.fixture
def base() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": range(100, 112),
            "idade": [20, 22, 30, 32, 40, 42, 25, 27, 35, 37, 45, 47],
            "renda": [2, 2.2, 3, 3.2, 4, 4.2, 2.5, 2.7, 3.5, 3.7, 4.5, 4.7],
            "regiao": ["S", "S", "N", "N", "S", "S", "N", "N", "S", "S", "N", "N"],
        },
        index=range(20, 32),
    )


def config(**alteracoes: object) -> ConfiguracaoSeparacao:
    valores = {
        "colunas_chave": ["id"],
        "colunas_similaridade": ["idade", "renda"],
        "colunas_comparabilidade": ["regiao"],
        "percentual_a": 50,
        "percentual_b": 50,
        "semente": 7,
    }
    valores.update(alteracoes)
    return ConfiguracaoSeparacao(**valores)


def test_separa_na_proporcao_e_preserva_linhas(base: pd.DataFrame) -> None:
    resultado = separar_publicos(base, config()).publicos

    assert len(resultado) == len(base)
    assert resultado["Grupo_AB"].value_counts().to_dict() == {"A": 6, "B": 6}
    assert set(resultado["id"]) == set(base["id"])


def test_mesma_semente_reproduz_a_divisao(base: pd.DataFrame) -> None:
    primeira = separar_publicos(base, config()).publicos["Grupo_AB"]
    segunda = separar_publicos(base, config()).publicos["Grupo_AB"]

    pd.testing.assert_series_equal(primeira, segunda)


def test_match_respeita_comparabilidade(base: pd.DataFrame) -> None:
    resultado = separar_publicos(base, config()).publicos
    regioes_por_id = base.set_index("id")["regiao"]
    linhas_b = resultado[resultado["Grupo_AB"] == "B"]

    for linha in linhas_b.itertuples():
        assert linha.Status_Match == "Pareado"
        assert regioes_por_id.loc[linha.Match_A_id] == linha.regiao


def test_funciona_com_indice_nao_sequencial(base: pd.DataFrame) -> None:
    resultado = separar_publicos(base, config()).publicos

    assert isinstance(resultado.index, pd.RangeIndex)
    assert resultado["Distancia_ao_Match"].notna().sum() == 6


def test_variavel_categorica_e_ausentes_sao_aceitos(base: pd.DataFrame) -> None:
    base.loc[20, "regiao"] = None
    base["perfil"] = ["x", "y"] * 6
    resultado = separar_publicos(
        base,
        config(colunas_similaridade=["idade", "perfil"]),
    ).publicos

    assert len(resultado) == 12


@pytest.mark.parametrize(
    ("alteracoes", "mensagem"),
    [
        ({"percentual_a": 60, "percentual_b": 60}, "soma"),
        ({"colunas_chave": []}, "chave"),
        ({"colunas_similaridade": []}, "similaridade"),
        ({"colunas_similaridade": ["inexistente"]}, "não encontradas"),
    ],
)
def test_valida_parametros(
    base: pd.DataFrame, alteracoes: dict[str, object], mensagem: str
) -> None:
    with pytest.raises(ValueError, match=mensagem):
        separar_publicos(base, config(**alteracoes))


def test_balanco_numerico_contem_diferenca_padronizada(base: pd.DataFrame) -> None:
    balanco = separar_publicos(base, config()).balanco_numerico

    assert set(balanco["Variavel"]) == {"idade", "renda"}
    assert np.isfinite(balanco["Diferenca_padronizada_B_menos_A"]).all()
