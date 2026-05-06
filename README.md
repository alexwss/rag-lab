# Projeto RAG-Lab: Ingestão e Validação de Contas de Energia

Este projeto tem como objetivo estudar e demonstrar o uso de Retrieval-Augmented Generation (RAG) aplicado à ingestão de dados e à validação simples de contas de energia.

## Visão geral

O foco principal é construir uma arquitetura de dados que permita:

- Capturar e processar informações de faturas de energia elétrica.
- Organizar os dados de forma estruturada para consultas e recuperação semântica.
- Utilizar modelos de linguagem com acesso a dados externos para responder perguntas e validar informações financeiras básicas.

## Motivações

- Aprender os principais componentes do fluxo RAG: ingestão, indexação, recuperação e geração.
- Avaliar como documentos de energia podem ser transformados em vetores e consultados por similaridade.
- Criar um processo de validação simples para detectar valores, datas, consumo e tarifas em contas de energia.

## Principais funcionalidades

- Ingestão de documentos de energia (PDF, texto ou CSV) para extração de dados relevantes.
- Normalização de campos como número da conta, data de emissão, leitura anterior, leitura atual, consumo e valor total.
- Construção de um índice vetorial para suporte a buscas semânticas sobre o histórico de faturas.
- Respostas automatizadas a perguntas como: "Qual foi o consumo em kWh da última fatura?", "O valor cobrado está dentro do esperado?" e "Qual é a diferença entre leitura atual e anterior?".
- Validação de regras simples, por exemplo:
  - o valor total corresponde à soma das tarifas aplicadas;
  - o consumo está coerente com as leituras indicadas;
  - a data de vencimento está após a data de emissão.

## Benefícios do projeto

- Dominar o processo de ingestão de dados para RAG.
- Entender como preparar e indexar documentos para consulta semântica.
- Validar como um modelo de linguagem pode ampliar a análise de dados de faturamento.
- Criar uma base para futuras funcionalidades de detecção de anomalias e automação de atendimento.

## Estrutura sugerida do projeto

1. `db/` — armazena dados e scripts de inicialização.
2. `rag-ingestion-app/` — código para ingestão, pré-processamento e criação de índice.
3. `rag-service-app/` — serviço que expõe APIs para consulta e validação de contas.

## Conclusão

O projeto RAG-Lab é uma iniciativa prática para aprender RAG com foco em um caso de uso realista: o monitoramento e validação de contas de energia. Ele combina engenharia de ingestão de dados, indexação semântica e uso de modelos de linguagem para fornecer validações claras e responder dúvidas sobre faturas de energia.

