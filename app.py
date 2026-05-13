import os
import re
import unicodedata
from dataclasses import dataclass

from flask import Flask, render_template, request
import psycopg2
from psycopg2.extras import RealDictCursor


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/busca_voos",
)

app = Flask(__name__)


OPERATORS = {
    "e": "INTERSECT",
    "ou": "UNION",
    "exceto": "EXCEPT",
}

IGNORED_WORDS = {
    "voo",
    "voos",
    "de",
    "da",
    "do",
    "das",
    "dos",
    "companhia",
    "companhias",
    "aerea",
    "aereas",
    "aereo",
    "aereos",
}

TURN_ALIASES = {
    "manha": "manha",
    "matutino": "manha",
    "matutinos": "manha",
    "tarde": "tarde",
    "vespertino": "tarde",
    "vespertinos": "tarde",
    "noite": "noite",
    "noturno": "noite",
    "noturnos": "noite",
}

TURN_LABELS = {
    "manha": "manhã",
    "tarde": "tarde",
    "noite": "noite",
}


@dataclass(frozen=True)
class FilterTerm:
    kind: str
    value: str
    label: str


def get_connection():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def normalize(text):
    without_accents = unicodedata.normalize("NFKD", text)
    without_accents = "".join(
        char for char in without_accents if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", without_accents.lower()).strip()


def load_catalog():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT DISTINCT companhia FROM companhia_aerea ORDER BY companhia")
            companies = cursor.fetchall()
            cursor.execute("SELECT DISTINCT cidade FROM cidades ORDER BY cidade")
            cities = cursor.fetchall()

    terms = {}
    for row in companies:
        company = row["companhia"]
        terms[normalize(company)] = FilterTerm("companhia", company, company)

    for row in cities:
        city = row["cidade"]
        terms[normalize(city)] = FilterTerm("cidade", city, city)

    for alias, turn in TURN_ALIASES.items():
        terms[alias] = FilterTerm("turno", turn, TURN_LABELS[turn])

    return terms


def tokenize_search(search):
    normalized = normalize(search)
    words = re.findall(r"[\w]+", normalized, flags=re.UNICODE)
    return [word for word in words if word not in IGNORED_WORDS]


def parse_search(search):
    catalog = load_catalog()
    words = tokenize_search(search)
    parts = []
    index = 0

    while index < len(words):
        word = words[index]

        if word in OPERATORS:
            parts.append(word)
            index += 1
            continue

        match = None
        match_size = 0
        remaining = len(words) - index

        for size in range(remaining, 0, -1):
            candidate = " ".join(words[index : index + size])
            if candidate in catalog:
                match = catalog[candidate]
                match_size = size
                break

        if not match:
            raise ValueError(f"Termo nao reconhecido: '{word}'")

        parts.append(match)
        index += match_size

    filters = [part for part in parts if isinstance(part, FilterTerm)]
    if not filters:
        raise ValueError("Informe pelo menos uma companhia, cidade ou turno.")

    normalized_parts = []
    previous_was_filter = False
    for part in parts:
        is_filter = isinstance(part, FilterTerm)
        if is_filter and previous_was_filter:
            normalized_parts.append("e")
        normalized_parts.append(part)
        previous_was_filter = is_filter

    if not isinstance(normalized_parts[0], FilterTerm):
        raise ValueError("A busca deve comecar com uma companhia, cidade ou turno.")
    if not isinstance(normalized_parts[-1], FilterTerm):
        raise ValueError("A busca nao pode terminar com operador.")

    for left, right in zip(normalized_parts, normalized_parts[1:]):
        if isinstance(left, str) and isinstance(right, str):
            raise ValueError("Use apenas um operador por vez entre os termos.")

    return normalized_parts


def atomic_query(term):
    column_by_kind = {
        "companhia": "ca.companhia",
        "cidade": "ca.cidade",
        "turno": "c.turno",
    }
    column = column_by_kind[term.kind]

    sql = f"""
        SELECT ca.companhia, ca.cidade, c.turno
        FROM companhia_aerea ca
        JOIN cidades c ON c.cidade = ca.cidade
        WHERE {column} = %s
    """
    return sql, [term.value]


def build_sql(parts):
    sql_fragments = []
    params = []

    for part in parts:
        if isinstance(part, FilterTerm):
            sql, term_params = atomic_query(part)
            sql_fragments.append(f"({sql})")
            params.extend(term_params)
        else:
            sql_fragments.append(OPERATORS[part])

    sql = "\n".join(sql_fragments)
    sql = f"""
        SELECT companhia, cidade, turno
        FROM (
            {sql}
        ) resultado
        ORDER BY companhia, cidade, turno
    """
    return sql, params


def group_results(rows):
    grouped = {}
    for row in rows:
        key = (row["companhia"], row["cidade"])
        grouped.setdefault(key, []).append(TURN_LABELS.get(row["turno"], row["turno"]))

    return [
        {"companhia": company, "cidade": city, "turnos": turns}
        for (company, city), turns in grouped.items()
    ]


def describe_parts(parts):
    labels = []
    for part in parts:
        labels.append(part.label if isinstance(part, FilterTerm) else part.upper())
    return " ".join(labels)


@app.get("/")
def index():
    search = request.args.get("q", "").strip()
    grouped = []
    sql = ""
    params = []
    parsed = ""
    error = ""

    if search:
        try:
            parts = parse_search(search)
            parsed = describe_parts(parts)
            sql, params = build_sql(parts)
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql, params)
                    rows = cursor.fetchall()
            grouped = group_results(rows)
        except Exception as exc:
            error = str(exc)

    return render_template(
        "index.html",
        search=search,
        grouped=grouped,
        sql=sql,
        params=params,
        parsed=parsed,
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True)
