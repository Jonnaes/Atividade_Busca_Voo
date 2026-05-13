# Busca de Voos com Flask e PostgreSQL

Aplicacao pequena que transforma buscas em linguagem simples em consultas SQL sobre companhias aereas, cidades e turnos de voo.

## Estrutura

- `app.py`: aplicacao Flask e tradutor da busca para SQL usando `psycopg2-binary`.
- `schema.sql`: criacao das tabelas e dados iniciais.
- `init_db.py`: inicializacao do banco usando Python.
- `templates/index.html`: pagina principal.
- `static/style.css`: estilos da interface.
- `requirements.txt`: dependencias do projeto.

## Buscas aceitas

A aplicacao entende os operadores:

- `e`: intersecao dos resultados usando `INTERSECT`
- `ou`: uniao dos resultados usando `UNION`
- `exceto`: diferenca entre resultados usando `EXCEPT`

Exemplos:

- `voos latam`
- `voos latam e manhã`
- `voos latam manaus`
- `voos latam ou noite`
- `voos gol exceto noturnos`

Quando dois termos aparecem sem operador, como em `voos latam manaus`, a aplicacao assume `e`.

## Preparar o ambiente virtual

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Preparar o PostgreSQL

Crie um banco chamado `busca_voos`.

Depois, execute uma das opcoes abaixo.

Com `psql`:

```powershell
psql -U postgres -d busca_voos -f schema.sql
```

Ou pelo script Python:

```powershell
python init_db.py
```

Por padrao, a aplicacao usa:

```text
postgresql://postgres:postgres@localhost:5432/busca_voos
```

Se seu usuario, senha ou banco forem diferentes, defina a variavel `DATABASE_URL`:

```powershell
$env:DATABASE_URL="postgresql://usuario:senha@localhost:5432/busca_voos"
```

## Rodar

Com o ambiente virtual ativado:

```powershell
python app.py
```

Acesse:

```text
http://127.0.0.1:5000
```

## Tabelas usadas

`companhia_aerea`

| companhia | cidade |
| --- | --- |
| latam | sjc |
| latam | bel |
| gol | bel |
| azul | campinas |

`cidades`

| cidade | turno |
| --- | --- |
| sjc | tarde |
| sjc | noite |
| bel | manha |
| campinas | noite |

## Como o SQL e montado

Cada termo reconhecido vira uma consulta individual com `JOIN`:

```sql
SELECT ca.companhia, ca.cidade, c.turno
FROM companhia_aerea ca
JOIN cidades c ON c.cidade = ca.cidade
WHERE ...
```

Depois, os operadores da busca combinam essas consultas:

- `latam e manhã`: `INTERSECT`
- `latam ou noite`: `UNION`
- `gol exceto noturnos`: `EXCEPT`
