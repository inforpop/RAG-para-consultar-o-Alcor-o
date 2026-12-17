"""Pré-processamento de texto em português."""
import re
import unicodedata

STOPWORDS = set("""
a o as os um uma uns umas de da do das dos dum duma em na no nas nos num numa
por pela pelo pelas pelos para pra com sem sob sobre entre ate até e ou mas
que se nao não sim ja já mais menos muito muita muitos muitas tao tão
eu tu ele ela nos nós vos vós eles elas me te lhe lhes meu minha meus minhas
teu tua seu sua seus suas nosso nossa vosso vossa isto isso aquilo este esta
esse essa aquele aquela estes estas esses essas ao aos à às é era foi ser sao são
ha há tem ter qual quais quando onde como porque porquê quem cujo cuja
o que diz fala sobre alcorao alcorão corao corão
""".split())


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9\s]", " ", texto)


def tokenizar(texto: str):
    return [t for t in normalizar(texto).split() if t not in STOPWORDS and len(t) > 1]


def preprocessar(texto: str) -> str:
    return " ".join(tokenizar(texto))
