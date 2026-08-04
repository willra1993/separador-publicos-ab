"""Regra de negócio para separação e pareamento de públicos A/B."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import isclose

import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

COLUNA_GRUPO = "Grupo_AB"
COLUNA_DISTANCIA = "Distancia_ao_Match"
COLUNA_STATUS = "Status_Match"
COLUNA_SEMENTE = "Semente_AB"


@dataclass(frozen=True, slots=True)
class ConfiguracaoSeparacao:
    """Parâmetros necessários para criar uma separação A/B."""

    colunas_chave: Sequence[str]
    colunas_similaridade: Sequence[str]
    colunas_comparabilidade: Sequence[str] = ()
    percentual_a: float = 50.0
    percentual_b: float = 50.0
    semente: int = 42


@dataclass(frozen=True, slots=True)
class ResultadoSeparacao:
    """Tabelas geradas pelo processamento."""

    publicos: pd.DataFrame
    resumo: pd.DataFrame
    balanco_numerico: pd.DataFrame


def _validar_entrada(df: pd.DataFrame, config: ConfiguracaoSeparacao) -> None:
    if df.empty:
        raise ValueError("A base precisa conter pelo menos dois registros.")
    if len(df) < 2:
        raise ValueError("A base precisa conter pelo menos dois registros.")
    if not config.colunas_chave:
        raise ValueError("Selecione pelo menos uma variável chave.")
    if not config.colunas_similaridade:
        raise ValueError("Selecione pelo menos uma variável de similaridade.")
    if not (0 < config.percentual_a < 100 and 0 < config.percentual_b < 100):
        raise ValueError("Os percentuais de A e B devem estar entre 0 e 100.")
    if not isclose(config.percentual_a + config.percentual_b, 100.0, abs_tol=1e-9):
        raise ValueError("A soma das proporções A e B deve ser 100.")

    selecionadas = list(
        dict.fromkeys(
            [
                *config.colunas_chave,
                *config.colunas_similaridade,
                *config.colunas_comparabilidade,
            ]
        )
    )
    ausentes = [coluna for coluna in selecionadas if coluna not in df.columns]
    if ausentes:
        raise ValueError(f"Colunas não encontradas: {', '.join(map(str, ausentes))}.")

    reservadas = {COLUNA_GRUPO, COLUNA_DISTANCIA, COLUNA_STATUS, COLUNA_SEMENTE}
    reservadas.update(f"Match_A_{chave}" for chave in config.colunas_chave)
    conflitos = sorted(reservadas.intersection(map(str, df.columns)))
    if conflitos:
        raise ValueError(
            "A base já possui colunas reservadas pelo aplicativo: " + ", ".join(conflitos) + "."
        )


def _preparar_features(df: pd.DataFrame, colunas: Sequence[str]) -> np.ndarray:
    """Converte variáveis mistas em uma matriz numérica para cálculo de distância."""

    partes: list[np.ndarray] = []
    numericas = [coluna for coluna in colunas if is_numeric_dtype(df[coluna])]
    categoricas = [coluna for coluna in colunas if coluna not in numericas]

    if numericas:
        frame_numerico = df[numericas].apply(pd.to_numeric, errors="coerce")
        medianas = frame_numerico.median(numeric_only=True)
        frame_numerico = frame_numerico.fillna(medianas).fillna(0.0)
        partes.append(StandardScaler().fit_transform(frame_numerico.to_numpy(dtype=float)))

    if categoricas:
        frame_categorico = df[categoricas].astype("string").fillna("<AUSENTE>")
        one_hot = pd.get_dummies(frame_categorico, dummy_na=False, dtype=float)
        partes.append(one_hot.to_numpy(dtype=float))

    if not partes:
        raise ValueError("Não foi possível preparar as variáveis de similaridade.")
    return np.concatenate(partes, axis=1)


def _obter_estratos(df: pd.DataFrame, colunas: Sequence[str]) -> list[np.ndarray]:
    if not colunas:
        return [np.arange(len(df), dtype=int)]

    marcador_ausente = "<AUSENTE>"
    chaves = df[list(colunas)].astype("string").fillna(marcador_ausente)
    codigos = pd.util.hash_pandas_object(chaves, index=False).to_numpy()
    return [np.flatnonzero(codigos == codigo) for codigo in pd.unique(codigos)]


def _alocar_grupo_b(
    estratos: list[np.ndarray], total_registros: int, percentual_b: float, rng: np.random.Generator
) -> np.ndarray:
    """Aloca o total exato de B entre estratos pelo método dos maiores restos."""

    total_b = int(round(total_registros * percentual_b / 100.0))
    total_b = min(max(total_b, 1), total_registros - 1)
    proporcao_b = percentual_b / 100.0

    expectativas = np.array([len(estrato) * proporcao_b for estrato in estratos])
    quantidades = np.floor(expectativas).astype(int)
    faltantes = total_b - int(quantidades.sum())

    if faltantes > 0:
        restos = expectativas - quantidades
        desempate = rng.random(len(estratos))
        ordem = np.lexsort((desempate, -restos))
        for indice in ordem[:faltantes]:
            quantidades[indice] += 1
    elif faltantes < 0:
        restos = expectativas - quantidades
        desempate = rng.random(len(estratos))
        ordem = np.lexsort((desempate, restos))
        for indice in ordem[:-faltantes]:
            quantidades[indice] -= 1

    escolhidos: list[np.ndarray] = []
    for estrato, quantidade in zip(estratos, quantidades, strict=True):
        if quantidade:
            escolhidos.append(rng.choice(estrato, size=quantidade, replace=False))
    return np.concatenate(escolhidos).astype(int) if escolhidos else np.array([], dtype=int)


def _parear_registros(
    resultado: pd.DataFrame,
    features: np.ndarray,
    estratos: list[np.ndarray],
    colunas_chave: Sequence[str],
) -> None:
    for chave in colunas_chave:
        resultado[f"Match_A_{chave}"] = pd.Series(pd.NA, index=resultado.index, dtype="object")
    resultado[COLUNA_DISTANCIA] = np.nan
    resultado[COLUNA_STATUS] = "Não aplicável (grupo A)"

    for estrato in estratos:
        posicoes_a = estrato[resultado.iloc[estrato][COLUNA_GRUPO].to_numpy() == "A"]
        posicoes_b = estrato[resultado.iloc[estrato][COLUNA_GRUPO].to_numpy() == "B"]
        if not len(posicoes_b):
            continue
        if not len(posicoes_a):
            resultado.loc[posicoes_b, COLUNA_STATUS] = "Sem par elegível"
            continue

        vizinhos = NearestNeighbors(n_neighbors=1).fit(features[posicoes_a])
        distancias, indices_locais = vizinhos.kneighbors(features[posicoes_b])
        matches_a = posicoes_a[indices_locais[:, 0]]

        resultado.loc[posicoes_b, COLUNA_DISTANCIA] = distancias[:, 0]
        resultado.loc[posicoes_b, COLUNA_STATUS] = "Pareado"
        for chave in colunas_chave:
            coluna_match = f"Match_A_{chave}"
            resultado.loc[posicoes_b, coluna_match] = resultado.loc[matches_a, chave].to_numpy()


def _criar_resumo(resultado: pd.DataFrame, config: ConfiguracaoSeparacao) -> pd.DataFrame:
    total = len(resultado)
    contagem_a = int((resultado[COLUNA_GRUPO] == "A").sum())
    contagem_b = int((resultado[COLUNA_GRUPO] == "B").sum())
    pareados = int((resultado[COLUNA_STATUS] == "Pareado").sum())
    sem_par = int((resultado[COLUNA_STATUS] == "Sem par elegível").sum())
    distancia_media = resultado.loc[resultado[COLUNA_STATUS] == "Pareado", COLUNA_DISTANCIA].mean()

    metricas = [
        ("Total de registros", total),
        ("Registros no grupo A", contagem_a),
        ("Registros no grupo B", contagem_b),
        ("Percentual realizado de A", contagem_a / total * 100),
        ("Percentual realizado de B", contagem_b / total * 100),
        ("Registros de B pareados", pareados),
        ("Registros de B sem par elegível", sem_par),
        ("Distância média dos matches", distancia_media),
        ("Semente aleatória", config.semente),
    ]
    return pd.DataFrame(metricas, columns=["Metrica", "Valor"])


def _criar_balanco_numerico(
    resultado: pd.DataFrame, colunas_similaridade: Sequence[str]
) -> pd.DataFrame:
    linhas: list[dict[str, object]] = []
    for coluna in colunas_similaridade:
        if not is_numeric_dtype(resultado[coluna]):
            continue
        serie_a = pd.to_numeric(
            resultado.loc[resultado[COLUNA_GRUPO] == "A", coluna], errors="coerce"
        )
        serie_b = pd.to_numeric(
            resultado.loc[resultado[COLUNA_GRUPO] == "B", coluna], errors="coerce"
        )
        media_a, media_b = serie_a.mean(), serie_b.mean()
        variancia_combinada = (serie_a.var(ddof=1) + serie_b.var(ddof=1)) / 2
        desvio_combinado = np.sqrt(variancia_combinada)
        diferenca_padronizada = (
            (media_b - media_a) / desvio_combinado
            if pd.notna(desvio_combinado) and desvio_combinado > 0
            else np.nan
        )
        linhas.append(
            {
                "Variavel": coluna,
                "Media_A": media_a,
                "Media_B": media_b,
                "Diferenca_padronizada_B_menos_A": diferenca_padronizada,
            }
        )
    return pd.DataFrame(
        linhas,
        columns=[
            "Variavel",
            "Media_A",
            "Media_B",
            "Diferenca_padronizada_B_menos_A",
        ],
    )


def separar_publicos(df: pd.DataFrame, config: ConfiguracaoSeparacao) -> ResultadoSeparacao:
    """Separa a base e encontra, para cada registro de B, o match elegível mais próximo."""

    _validar_entrada(df, config)
    resultado = df.copy(deep=True).reset_index(drop=True)
    features = _preparar_features(resultado, config.colunas_similaridade)
    estratos = _obter_estratos(resultado, config.colunas_comparabilidade)
    rng = np.random.default_rng(config.semente)
    posicoes_b = _alocar_grupo_b(estratos, len(resultado), config.percentual_b, rng)

    resultado[COLUNA_GRUPO] = "A"
    resultado.loc[posicoes_b, COLUNA_GRUPO] = "B"
    _parear_registros(resultado, features, estratos, config.colunas_chave)
    resultado[COLUNA_SEMENTE] = config.semente

    return ResultadoSeparacao(
        publicos=resultado,
        resumo=_criar_resumo(resultado, config),
        balanco_numerico=_criar_balanco_numerico(resultado, config.colunas_similaridade),
    )
