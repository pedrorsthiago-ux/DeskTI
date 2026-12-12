# DeskTI — Sistema de Atendimento do Setor de TI

## 1. Integrantes

- Lázaro Henrique Pereira Oliveira
- Maria Luisa Amorim Fonseca
- Maysa da Silva Rocha
- Pedro Thiago Rodrigues de Sousa

## 2. Setor atendido

Setor de Tecnologia da Informação (TI) — IFPI Campus Paulistana.

## 3. Descrição do projeto

O DeskTI é um sistema web desenvolvido com a finalidade de facilitar a comunicação entre os usuários e o setor de Tecnologia da Informação do IFPI.

O sistema busca automatizar processos de atendimento, organizar solicitações e agendamentos e facilitar o gerenciamento dos serviços prestados pelo setor.

## 4. Tecnologias utilizadas

- **Python:** linguagem de programação principal.
- **Flask:** framework utilizado no desenvolvimento da aplicação web.
- **MySQL:** sistema de gerenciamento do banco de dados.
- **HTML:** estruturação das páginas.
- **CSS:** estilização e organização visual.
- **JavaScript:** implementação de funcionalidades e interações nas páginas.

## 5. Funcionalidades desenvolvidas

### Área do aluno
- Login de usuários.
- Acesso ao painel principal.
- Cadastro de solicitações de equipamentos.
- Agendamento de serviços de TI.

### Área do administrador
- Acesso administrativo.
- Consulta de solicitações cadastradas.
- Consulta de agendamentos.
- Edição e exclusão de registros.

### Segurança e validações
- Controle de acesso por tipo de usuário.
- Proteção das rotas administrativas.
- Validação dos formulários.
- Proteção contra requisições sem token CSRF.

## 6. Banco de dados

O sistema utiliza o banco de dados MySQL, composto por três tabelas principais:

- **usuarios:** armazena os dados dos usuários e seus tipos de acesso.
- **solicitacoes:** armazena as solicitações de equipamentos e seus respectivos status.
- **agendamentos:** armazena os dados dos agendamentos de serviços.

As tabelas possuem relacionamentos por meio do identificador do usuário (`usuario_id`).

## 7. Status do projeto

O projeto encontra-se em desenvolvimento, com as funcionalidades principais implementadas e testadas.

**Etapas desenvolvidas:**
- Marcos 4 e 5: desenvolvimento dos formulários e integração com o banco de dados.
- Marcos 6 e 7: documentação, testes, organização das evidências e preparação para hospedagem.

**Hospedagem:** ainda não iniciada. Atualmente, o sistema é executado localmente por meio do Flask.

## 8. Funcionalidades planejadas

- Disponibilização do sistema na internet.
- Continuação dos testes e ajustes.
- Aperfeiçoamento da organização dos atendimentos.
- Finalização da documentação do projeto.

## 9. Execução do projeto

O sistema utiliza Python, Flask e MySQL.

Para executar a aplicação, é necessário configurar o banco de dados, preparar as variáveis de ambiente e instalar as dependências utilizadas pelo projeto.

Após a configuração, a aplicação pode ser iniciada pelo arquivo `app.py`, localizado na pasta `Conexao`.