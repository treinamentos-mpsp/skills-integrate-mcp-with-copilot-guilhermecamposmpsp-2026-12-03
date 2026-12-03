# API de Atividades da Mergington High School

Uma aplicação FastAPI super simples que permite aos estudantes visualizar e se inscrever em atividades extracurriculares.

## Funcionalidades

- Visualizar todas as atividades extracurriculares disponíveis
- Professores autenticados podem inscrever e remover estudantes de atividades

## Primeiros Passos

1. Instale as dependências:

   ```
   pip install fastapi uvicorn
   ```

2. Execute a aplicação:

   ```
   uvicorn app:app --reload --app-dir src
   ```

3. Abra seu navegador e vá para:
   - Documentação da API: http://localhost:8000/docs
   - Documentação alternativa: http://localhost:8000/redoc

## Contas de professores

Crie uma conta local antes de acessar o modo administrador:

```sh
python src/create_teacher.py nome_de_usuario
```

O comando solicita a senha de forma interativa e armazena seu hash em `src/teachers.json`, arquivo ignorado pelo Git. Use senhas de pelo menos 12 caracteres e mantenha o arquivo privado. Para usar outro caminho, defina `TEACHERS_FILE` tanto ao criar a conta quanto ao iniciar o servidor.

Na aplicação, professores podem entrar pelo botão no cabeçalho. Visitantes continuam vendo as atividades e os participantes, mas somente professores autenticados podem alterar inscrições.

As sessões ficam na memória do processo, expiram em oito horas e são perdidas ao reiniciar o servidor. Para publicar a aplicação, utilize HTTPS e defina `SESSION_COOKIE_SECURE=true`; a implementação atual não oferece sessões compartilhadas entre processos nem limitação de tentativas de login.

## Testes

```sh
pip install httpx
python -m unittest discover -s tests -v
```

## Endpoints da API

| Método | Endpoint                                                          | Descrição                                                           |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Obter todas as atividades com seus detalhes e contagem atual de participantes |
| POST   | `/auth/login`                                                     | Autenticar professor com usuário e senha em JSON                    |
| GET    | `/auth/session`                                                   | Consultar o estado da sessão                                       |
| POST   | `/auth/logout`                                                    | Encerrar a sessão                                                   |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Inscrever estudante (requer login de professor)                     |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Cancelar inscrição (requer login de professor)                  |

## Modelo de Dados

A aplicação usa um modelo de dados simples com identificadores significativos:

1. **Atividades** - Usa o nome da atividade como identificador:

   - Descrição
   - Cronograma
   - Número máximo de participantes permitidos
   - Lista de emails de estudantes que estão inscritos

2. **Estudantes** - Usa email como identificador:
   - Nome
   - Nível da série

Todos os dados são armazenados na memória, o que significa que os dados serão resetados quando o servidor reiniciar.
