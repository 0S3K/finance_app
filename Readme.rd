Para rodar o ngrok:
.\ngrok http 8000

🧠 Visão Geral da Arquitetura

    Seu sistema é uma aplicação desktop + servidor local/remoto, com:

    Front-end desktop (interface gráfica)

    Back-end API (controle de usuários, autenticação, regras)

    Banco de dados relacional

    Infraestrutura containerizada (Docker)

    Controle de acesso por usuário/senha

    Possibilidade de uso local ou em rede (LAN / Internet)

🖥️ FRONT-END (Aplicação Desktop)
🧩 Linguagem

    Python 3.12+

    🎨 Interface Gráfica

    Tkinter

    ttk (Themed Tk widgets)

    🔎 Funcionalidades implementadas no Front

    Interface desktop nativa (Windows)

    Navegação por teclado:

    Setas

    Tab

    Enter

    Campos com:

    Auto-complete

    Filtro dinâmico (categorias, contas)

    Controle de foco

    Formulários modais

    Validações de dados

    Comunicação com API (ou banco local, conforme modo)

    📊 Gráficos

    Matplotlib

    Integração com Tk (FigureCanvasTkAgg)

📦 Empacotamento

    PyInstaller

    Geração de .exe

    Execução sem Python instalado

    Banco externo ao executável

🔙 BACK-END (Servidor / API)
🧩 Linguagem

    Python 3.12

    ⚙️ Framework Web

    FastAPI

    API REST

    Inicialização com eventos (startup)

    Validação automática de dados

🌐 Servidor ASGI

    Uvicorn

🔐 SEGURANÇA & AUTENTICAÇÃO
🔑 Hash de Senha

    Passlib

    bcrypt

    Hash seguro

    Verificação de senha

    Proteção contra rainbow tables

🔐 Autenticação

    JWT (JSON Web Token)

    Biblioteca:

    python-jose

🔒 Controle de Usuários

    Criar usuário

    Ativar / desativar usuário

    Perfil:

    Admin

    Usuário comum

    Login protegido

    Bloqueio de acesso ao sistema quando usuário está inativo

🗄️ BANCO DE DADOS
Local (Desktop)

    SQLite

    Persistência automática

    Banco fora do .exe

    Migração automática de tabelas

    Servidor

    PostgreSQL 16

    Acesso multiusuário

    Controle centralizado

    Persistência via volume Docker

    🔌 ORM / Conexão

    SQLAlchemy

    psycopg (PostgreSQL driver)

🐳 INFRAESTRUTURA
📦 Containerização

    Docker

    Docker Compose

    Containers
    Serviço	Tecnologia
    API	Python + FastAPI
    Banco	PostgreSQL 16
    Volumes

    Persistência de dados do banco

    Dados não são perdidos ao reiniciar     

⚙️ AUTOMAÇÃO & SISTEMA
🪟 Windows 11

    Inicialização automática no boot

    Execução após login do usuário

    🕒 Auto Start

    .cmd no Startup do Windows

    Aguarda Docker iniciar

    Sobe containers automaticamente

    📄 EXPORTAÇÃO & RELATÓRIOS (Planejado / Parcial)

    Excel

    openpyxl / pandas

    PDF

    reportlab (sugestão)

    Relatórios filtráveis

    Gráficos dinâmicos

📁 CONTROLE DE DEPENDÊNCIAS
📜 requirements.txt

    Inclui:

    fastapi

    uvicorn

    sqlalchemy

    psycopg

    passlib

    bcrypt

    python-jose

    matplotlib

    pydantic

    🌍 USO EM REDE (LAN / Internet)

    API exposta em:

    http://<IP_DO_SERVIDOR>:8000


    Múltiplos usuários acessando

    Controle central de permissões

    Usuários podem ser bloqueados remotamente

🧩 PADRÕES E BOAS PRÁTICAS UTILIZADAS

    Arquitetura cliente-servidor

    Separação:

    UI

    Lógica

    Persistência

    Segurança por hash + token

    Containers isolados

    Persistência desacoplada do executável

    Inicialização automática controlada

    📌 Se quiser, posso:

    Montar um diagrama de arquitetura

    Criar um README profissional

    Gerar documentação técnica

    Preparar instalador (.msi / Inno Setup)

    Criar modo offline / online automático

    Só me diga 👍