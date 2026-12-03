"""Verificador QA de integridad bibliográfica y metadatos DOI contra Crossref.

Valida que `docs/referencias.bib` cumpla los criterios de piso del PFC:
1. Mínimo 18 referencias totales y cobertura de artículos recientes (2021-2026).
2. Consistencia bidireccional 100 % con las citas `\\cite{...}` de `docs/main.tex`.
3. Correspondencia exacta de DOI, año, revista, título y apellidos de autores
   frente a la API pública de Crossref (`https://api.crossref.org/works/<doi>`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Set, Tuple

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_BIB_PATH = os.path.join(ROOT_DIR, "docs", "referencias.bib")
DEFAULT_TEX_PATH = os.path.join(ROOT_DIR, "docs", "main.tex")
USER_AGENT = "UTEQ-BolsaEmpleo-QAVerifier/1.0 (mailto:hzambranor@uteq.edu.ec)"

ENTRY_HEADER_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE)
FIELD_RE = re.compile(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", re.DOTALL)
CITE_RE = re.compile(r"\\cite[a-zA-Z*]*\{([^}]+)\}")
DOI_FORMAT_RE = re.compile(r"^10\.\d{4,9}/\S+$")


def normalizar_texto(texto: str) -> str:
    """Normaliza acentos, comandos LaTeX comunes y puntuación para comparación."""
    limpio = texto.replace("---", " ").replace("--", " ")
    limpio = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", limpio)
    limpio = limpio.replace("{", "").replace("}", "")
    limpio = unicodedata.normalize("NFKD", limpio)
    limpio = "".join(ch for ch in limpio if not unicodedata.combining(ch))
    limpio = re.sub(r"[^a-zA-Z0-9\s]", " ", limpio).lower()
    return re.sub(r"\s+", " ", limpio).strip()


def parsear_bib(ruta_bib: str) -> List[Dict[str, object]]:
    """Extrae las entradas BibTeX y sus campos clave desde un archivo `.bib`."""
    with open(ruta_bib, "r", encoding="utf-8") as archivo:
        contenido = archivo.read()

    entradas: List[Dict[str, object]] = []
    coincidencias = list(ENTRY_HEADER_RE.finditer(contenido))
    for indice, match in enumerate(coincidencias):
        inicio = match.end()
        fin = coincidencias[indice + 1].start() if indice + 1 < len(coincidencias) else len(contenido)
        bloque = contenido[inicio:fin]
        campos = {
            m.group(1).lower(): re.sub(r"\s+", " ", m.group(2)).strip()
            for m in FIELD_RE.finditer(bloque)
        }
        entradas.append(
            {
                "tipo": match.group(1).lower(),
                "clave": match.group(2).strip(),
                "campos": campos,
            }
        )
    return entradas


def extraer_citas_tex(ruta_tex: str) -> Set[str]:
    """Devuelve el conjunto de claves citadas mediante `\\cite{...}` en un `.tex`."""
    with open(ruta_tex, "r", encoding="utf-8") as archivo:
        lineas = [
            linea.split("%", 1)[0]
            for linea in archivo
            if not linea.lstrip().startswith("%")
        ]
    texto_sin_comentarios = "\n".join(lineas)
    claves: Set[str] = set()
    for match in CITE_RE.finditer(texto_sin_comentarios):
        for clave in match.group(1).split(","):
            limpia = clave.strip()
            if limpia:
                claves.add(limpia)
    return claves


def extraer_apellidos_bib(campo_autor: str) -> List[str]:
    """Obtiene los apellidos normalizados desde un campo `author` en formato BibTeX."""
    apellidos: List[str] = []
    for autor in campo_autor.split(" and "):
        autor = autor.strip()
        if not autor:
            continue
        if "," in autor:
            apellido = autor.split(",", 1)[0].strip()
        else:
            apellido = autor.split()[-1].strip()
        apellidos.append(normalizar_texto(apellido))
    return apellidos


def validar_estructura_local(
    entradas: List[Dict[str, object]],
    claves_citadas: Set[str],
    min_referencias: int = 18,
) -> List[str]:
    """Ejecuta validaciones deterministas sin red sobre `.bib` y `.tex`."""
    errores: List[str] = []
    if len(entradas) < min_referencias:
        errores.append(
            f"Se esperaban al menos {min_referencias} referencias y se encontraron {len(entradas)}."
        )

    claves_vistas: Set[str] = set()
    for entrada in entradas:
        clave = str(entrada["clave"])
        tipo = str(entrada["tipo"])
        campos = dict(entrada["campos"])  # type: ignore[arg-type]

        if clave in claves_vistas:
            errores.append(f"Clave BibTeX duplicada: {clave}")
        claves_vistas.add(clave)

        if tipo == "article":
            for requerido in ("author", "title", "journal", "year", "volume", "doi"):
                if not campos.get(requerido):
                    errores.append(f"[{clave}] Falta el campo obligatorio '{requerido}'.")
            if not campos.get("pages") and not campos.get("eid"):
                errores.append(f"[{clave}] Debe incluir 'pages' o 'eid'.")
            doi = campos.get("doi", "")
            if doi and not DOI_FORMAT_RE.match(doi):
                errores.append(f"[{clave}] Formato de DOI inválido: {doi}")
            anio = campos.get("year", "")
            if not anio.isdigit() or not (2021 <= int(anio) <= 2026):
                errores.append(f"[{clave}] Año fuera del rango 2021-2026: {anio}")

    faltantes_en_bib = sorted(claves_citadas - claves_vistas)
    sin_citar_en_tex = sorted(claves_vistas - claves_citadas)
    if faltantes_en_bib:
        errores.append(f"Citas en main.tex inexistentes en referencias.bib: {faltantes_en_bib}")
    if sin_citar_en_tex:
        errores.append(f"Entradas en referencias.bib sin citar en main.tex: {sin_citar_en_tex}")

    return errores


def consultar_crossref(doi: str, timeout: float = 15.0) -> Dict[str, object]:
    """Consulta el registro oficial de un DOI en la API pública de Crossref."""
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
    peticion = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
        payload = json.loads(respuesta.read().decode("utf-8"))
    return payload["message"]


def validar_contra_crossref(entradas: List[Dict[str, object]]) -> Tuple[int, List[str]]:
    """Compara título, revista, año y apellidos de cada entrada con DOI en Crossref."""
    errores: List[str] = []
    verificados = 0

    for entrada in entradas:
        clave = str(entrada["clave"])
        campos = dict(entrada["campos"])  # type: ignore[arg-type]
        doi = campos.get("doi")
        if not doi:
            continue

        try:
            remoto = consultar_crossref(doi)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as exc:
            errores.append(f"[{clave}] Error al resolver DOI '{doi}' en Crossref: {exc}")
            continue

        doi_remoto = str(remoto.get("DOI", "")).lower()
        if doi_remoto != doi.lower():
            errores.append(f"[{clave}] DOI difiere: local='{doi}' vs Crossref='{doi_remoto}'")

        titulo_local = normalizar_texto(campos.get("title", ""))
        titulos_remotos = [normalizar_texto(t) for t in remoto.get("title", [])]  # type: ignore[union-attr]
        if not any(titulo_local == tr or titulo_local in tr or tr in titulo_local for tr in titulos_remotos):
            errores.append(
                f"[{clave}] Título no coincide con Crossref: local='{campos.get('title')}' vs remoto={remoto.get('title')}"
            )

        revista_local = normalizar_texto(campos.get("journal", ""))
        revistas_remotas = [normalizar_texto(r) for r in remoto.get("container-title", [])]  # type: ignore[union-attr]
        if revistas_remotas and not any(
            revista_local == rr or revista_local in rr or rr in revista_local for rr in revistas_remotas
        ):
            errores.append(
                f"[{clave}] Revista no coincide: local='{campos.get('journal')}' vs remoto={remoto.get('container-title')}"
            )

        anios_remotos: Set[int] = set()
        for campo_fecha in ("issued", "published-print", "published-online"):
            bloque_fecha = remoto.get(campo_fecha)
            if isinstance(bloque_fecha, dict):
                partes = bloque_fecha.get("date-parts", [[]])
                if partes and partes[0] and isinstance(partes[0][0], int):
                    anios_remotos.add(partes[0][0])
        if anios_remotos and int(campos["year"]) not in anios_remotos:
            errores.append(
                f"[{clave}] Año no coincide: local={campos['year']} vs Crossref={sorted(anios_remotos)}"
            )

        apellidos_locales = extraer_apellidos_bib(campos.get("author", ""))
        apellidos_remotos = [
            normalizar_texto(a.get("family", ""))
            for a in remoto.get("author", [])  # type: ignore[union-attr]
            if isinstance(a, dict) and a.get("family")
        ]
        if apellidos_remotos != apellidos_locales:
            errores.append(
                f"[{clave}] Autores no coinciden exactamente: local={apellidos_locales} vs Crossref={apellidos_remotos}"
            )

        verificados += 1
        time.sleep(0.15)

    return verificados, errores


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica referencias BibTeX y DOIs contra Crossref.")
    parser.add_argument("--bib", default=DEFAULT_BIB_PATH, help="Ruta a referencias.bib")
    parser.add_argument("--tex", default=DEFAULT_TEX_PATH, help="Ruta a main.tex")
    parser.add_argument("--offline", action="store_true", help="Omitir consultas HTTP a Crossref")
    args = parser.parse_args()

    entradas = parsear_bib(args.bib)
    citas = extraer_citas_tex(args.tex)
    errores = validar_estructura_local(entradas, citas)

    verificados_crossref = 0
    if not args.offline:
        verificados_crossref, errores_remotos = validar_contra_crossref(entradas)
        errores.extend(errores_remotos)

    print(
        f"[QA-BIB] Entradas en .bib: {len(entradas)} | Citas únicas en main.tex: {len(citas)} | "
        f"DOIs verificados en Crossref: {verificados_crossref}"
    )
    if errores:
        for err in errores:
            print(f"  [ERROR] {err}", file=sys.stderr)
        return 1

    print("[QA-BIB] OK: 0 errores de estructura, citas y metadatos DOI.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
