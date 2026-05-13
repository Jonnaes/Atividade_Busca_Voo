DROP TABLE IF EXISTS cidades;
DROP TABLE IF EXISTS companhia_aerea;

CREATE TABLE companhia_aerea (
    companhia VARCHAR(80) NOT NULL,
    cidade VARCHAR(80) NOT NULL
);

CREATE TABLE cidades (
    cidade VARCHAR(80) NOT NULL,
    turno VARCHAR(20) NOT NULL CHECK (turno IN ('manha', 'tarde', 'noite'))
);

INSERT INTO companhia_aerea (companhia, cidade) VALUES
    ('latam', 'sjc'),
    ('latam', 'bel'),
    ('latam', 'manaus'),
    ('gol', 'bel'),
    ('gol', 'porto alegre'),
    ('gol', 'manaus'),
    ('azul', 'campinas'),
    ('azul', 'salvador');

INSERT INTO cidades (cidade, turno) VALUES
    ('sjc', 'tarde'),
    ('sjc', 'noite'),
    ('bel', 'manha'),
    ('manaus', 'tarde'),
    ('manaus', 'noite'),
    ('porto alegre', 'manha'),
    ('porto alegre', 'noite'),
    ('campinas', 'noite'),
    ('salvador', 'manha'),
    ('salvador', 'tarde');
