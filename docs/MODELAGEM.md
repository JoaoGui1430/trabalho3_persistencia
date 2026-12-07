# Modelagem das cinco coleções

Recorte: voos com tipo de linha N e origem ou destino no Nordeste, de agosto a outubro de 2026. Os cinco documentos são definidos em `app/schemas.py`; [o schema completo](modelos_documentais.json) descreve seus campos, tipos e validações.

## Identificação e tipos

| Coleção | Chave MongoDB `_id` | Campos e responsabilidades |
|---|---|---|
| `voos` | Hash estável de 24 caracteres da linha tratada | Empresa ICAO, número do voo, DI, modelo, assentos, origem/destino, UFs, descrições, situação, justificativa, referência, competência, codeshare, horários e medidas |
| `aerodromos` | ID oficial da ANAC em texto | CIAD, OACI, nome, município, UF, país, tipo de uso, situação, localização, operação diurna/noturna, municípios servidos, classes, certificação, validade e restrição |
| `pistas` | Hash estável de 24 caracteres dos dados da pista | ID oficial da pista, aeródromo, dimensões, resistência, pavimento, código de referência, cabeceiras, regras, iluminação e indicação de variantes |
| `empresas_aereas` | Código ICAO da empresa | Razão social, serviços, endereço, cidade, UF, CEP, telefone, e-mail, instrumento, data, situação e atualização da fonte |
| `concessoes` | Identificador legível derivado do contrato | Contrato original, objeto, códigos IATA, concessionária, CNPJ, indicador de 14 dígitos, assinatura, eficácia, prazo, listas OACI e atualização da fonte |

Todas têm mais de oito atributos no nível principal, além dos dados incorporados. A API expõe `_id` como `id`, mantendo a implementação do banco fora da resposta pública. Os identificadores não usam `ObjectId`: são strings definidas de forma reproduzível a partir da fonte.

Números de voo e códigos cadastrais são textos. Assentos e minutos são inteiros; coordenadas e dimensões são números. Booleanos, listas e documentos incorporados são armazenados nos tipos BSON correspondentes. Campos ausentes viram `null`. Zero continua sendo zero.

Datas sem horário, como referência e assinatura, são armazenadas como `datetime` à meia-noite UTC e expostas como datas. Os horários VRA recebem o fuso de Brasília (UTC-03:00) e são convertidos para UTC. O cliente PyMongo lê datas com informação de fuso.

## Documentos incorporados

Cada aeródromo incorpora `localizacao`, com latitude, longitude, altitude e coordenadas originais. Cada voo incorpora:

- `horarios`: partida prevista, partida real, chegada prevista e chegada real.
- `medidas`: desvios e atrasos de partida/chegada, duração e indicador de desvio maior que 24 horas.

Esses grupos pertencem ao documento principal, são lidos com ele e não têm existência independente. A incorporação representa uma composição 1:1 entre documento e grupo de informações, sem criar coleções artificiais. Horários continuam existindo no grupo mesmo quando algum valor é desconhecido.

## Referências

| Origem | Destino | Relação |
|---|---|---|
| `voos.empresa_icao` | `empresas_aereas._id` | Uma empresa possui N registros de voo |
| `voos.origem_id` | `aerodromos._id` | Um aeródromo é origem de N voos |
| `voos.destino_id` | `aerodromos._id` | Um aeródromo é destino de N voos |
| `pistas.aerodromo_id` | `aerodromos._id` | Um aeródromo possui N pistas |
| `concessoes.aeroportos_recorte_oaci[]` | `aerodromos.codigo_oaci` | Um contrato abrange um ou vários aeródromos |

Empresas e aeródromos têm relação N:N intermediada pelos voos: uma empresa opera em vários aeroportos e um aeroporto recebe várias empresas. Uma rota é representada pelo par de referências origem/destino de cada voo.

```mermaid
erDiagram
    EMPRESA_AEREA ||--o{ VOO : opera
    AERODROMO ||--o{ VOO : origem
    AERODROMO ||--o{ VOO : destino
    AERODROMO ||--o{ PISTA : possui
    CONCESSAO }o--o{ AERODROMO : referencia_contratual
```

O vínculo contratual não impõe unicidade histórica entre contrato e aeroporto, pois as fotografias cadastrais não garantem uma única concessão válida para todas as datas. Não há inferência de pista usada por um voo, pois o VRA não fornece essa informação. As referências são validadas pelo importador; MongoDB não fornece chaves estrangeiras automáticas.

## Medidas e limites de interpretação

Desvio é horário real menos horário previsto. Valores negativos representam antecipação. Atraso é o desvio limitado inferiormente a zero. Cancelados e realizados sem horário previsto recebem `null` para atraso desconhecido, sem substituição por zero. Duração é o intervalo entre chegada e partida reais, não uma medição comprovada de tempo no ar.

As medidas são calculadas na preparação dos CSVs e podem ser filtradas por documento na API. Sua interpretação exige denominadores explícitos: por exemplo, 568 voos realizados sem previsão não possuem atraso calculável.

A fonte possui o CNPJ `2791406300100` para um contrato de Natal: são 13 dígitos. O valor é preservado e `cnpj_tem_14_digitos=false` sinaliza a forma incompleta. O indicador confere somente o tamanho; não valida os dígitos verificadores dos demais CNPJs. Não se inventa um dígito para satisfazer a validação.

Uma alteração futura do conteúdo de uma linha VRA pode gerar outro hash. A reimportação é idempotente para os mesmos arquivos, mas não deve ser apresentada como conciliação automática de versões corrigidas da ANAC. O importador não exclui registros ausentes de uma nova versão.

## Índices e consultas

Além de `_id`, há índices únicos de OACI/ICAO e índices das consultas por empresa, horários previstos, par origem/destino, competência, UF/nome, aeródromo da pista e aeroporto da concessão. A ordenação usa `_id` como desempate. Textos são pesquisados com expressão regular escapada; não se promete que qualquer pesquisa por substring use um índice.

Os nomes de campos de ordenação e datas vêm de listas permitidas. Não são aceitos nomes de operadores MongoDB como campos arbitrários enviados pelo cliente.
