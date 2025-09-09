# 🚀 NASA Space Apps Challenge - Sistema de Matchmaking Inteligente

Sistema de inteligência artificial para formação automática de equipes para o NASA Space Apps Challenge, desenvolvido para maximizar a compatibilidade entre participantes e criar times diversos e balanceados.

## 🎯 Características Principais

### Regras Obrigatórias Implementadas ✅
- **Separação por idade**: Menores de 18 anos não podem ficar no mesmo time que maiores de 18 anos
- **Times 100% femininos**: Cria o máximo número possível de times exclusivamente femininos
- **Diversidade de áreas**: Membros dos times têm áreas de especialização diferentes
- **Compatibilidade de projetos**: Membros têm interesse em desafios similares ou compatíveis
- **Limite de tamanho**: Times de 3 a 6 pessoas

### Parâmetros Inteligentes Adicionais 🧠
- **Compatibilidade de fuso horário**: Prioriza participantes em fusos horários próximos
- **Balance de experiência**: Mistura níveis iniciante, intermediário e expert
- **Diversidade de skills**: Maximiza variedade de habilidades técnicas
- **Estilo de comunicação**: Agrupa estilos de comunicação compatíveis
- **Estilo de trabalho**: Balanceia líderes, colaboradores e consultores
- **Sobreposição de disponibilidade**: Considera datas disponíveis em comum

## 📊 Algoritmo de Scoring

O sistema usa um algoritmo de scoring ponderado com os seguintes pesos:

```python
WEIGHTS = {
    'project_compatibility': 0.30,    # Compatibilidade de projetos
    'skill_diversity': 0.25,          # Diversidade de habilidades  
    'area_diversity': 0.15,           # Diversidade de áreas
    'timezone_compatibility': 0.10,   # Compatibilidade de fuso
    'communication_style': 0.05,      # Estilo de comunicação
    'work_style': 0.05,              # Estilo de trabalho
    'experience_level': 0.05,        # Balance de experiência
    'availability_overlap': 0.05      # Sobreposição de disponibilidade
}
```

## 🛠️ Instalação e Configuração

### Pré-requisitos
- Python 3.8+
- MongoDB Atlas (ou instância local)

### 1. Instalar Dependências
```bash
pip install -r requirements.txt
```

### 2. Configuração do MongoDB
O sistema usa a string de conexão fornecida:
```
mongodb+srv://ghabryelhenrique_db_user:iTevbpl2GmM2tc2f@cluster0.bnqhryp.mongodb.net/nasa-spaceapps-matchmaking
```

Database: `nasa-spaceapps-matchmaking`
Collection: `participantprofiledocuments`

## 🚀 Como Usar

### 1. Execução Completa (Criar e Salvar Teams)
```bash
python save_teams_mongodb.py
```
Este script executa o processo completo:
- Conecta ao MongoDB
- Executa o algoritmo de matchmaking
- Salva os teams na coleção `teams`
- Atualiza status dos participantes

### 2. Visualizar Teams Salvos
```bash
python view_teams_mongodb.py
```
Menu interativo para:
- Ver estatísticas gerais
- Listar todos os teams
- Ver detalhes de um team específico
- Filtrar teams femininos
- Buscar por projeto
- Exportar para JSON

### 3. Teste com Dados Locais
```bash
python test_matchmaking.py
```

### 4. Uso Programático
```python
from matchmaking_algorithm import SpaceAppsMatchmaker

CONNECTION_STRING = "mongodb+srv://ghabryelhenrique_db_user:iTevbpl2GmM2tc2f@cluster0.bnqhryp.mongodb.net/nasa-spaceapps-matchmaking"

matchmaker = SpaceAppsMatchmaker(CONNECTION_STRING)
teams = matchmaker.create_teams()
matchmaker.print_team_summary(teams)
```

## 📋 Estrutura dos Dados

O sistema espera documentos com a seguinte estrutura no MongoDB:

```json
{
  "_id": {"$oid": "..."},
  "email": "usuario@email.com",
  "fullName": "Nome Completo",
  "isComplete": true,
  "education": "Graduando Ensino Superior",
  "expertiseLevel": "intermediate",
  "bio": "Descrição do participante...",
  "skills": ["Python", "React", "TensorFlow"],
  "languages": ["Portuguese", "English"],
  "preferences": {
    "teamSize": "medium",
    "projectType": ["project-1", "project-2"],
    "projectAreasOfInterest": ["ai-ml", "data-science"],
    "prefersFemaleOnlyTeam": false,
    "communicationStyle": "collaborative",
    "workStyle": "contributor",
    "interests": ["technology", "space"]
  },
  "availability": {
    "hoursPerWeek": 30,
    "timezone": "America/Sao_Paulo",
    "preferredWorkingHours": "18-22",
    "availableDates": ["2025-10-04", "2025-10-05"]
  },
  "participationGoals": ["learning", "networking"],
  "challengesInterests": ["space-exploration", "climate-change"],
  "projects": [...],
  "workExperience": [...]
}
```

## 📈 Outputs

### 1. Coleção MongoDB `teams`
Os teams são salvos no MongoDB com estrutura completa:
```json
{
  "team_id": 1,
  "team_name": "Team 001",
  "size": 5,
  "is_female_only": true,
  "team_type": "female_only",
  "created_at": "2025-09-08T...",
  "status": "active",
  "statistics": {
    "skill_diversity": {
      "total_skills": 15,
      "unique_skills": 12,
      "diversity_ratio": 0.8,
      "top_skills": [...]
    },
    "project_compatibility": {
      "common_projects": ["project-1", "project-2"],
      "compatibility_score": 0.85
    },
    "demographics": {
      "age_range": "21-28",
      "avg_age": 24.2,
      "experience_distribution": {...}
    }
  },
  "members": [
    {
      "member_id": 1,
      "participant_object_id": "...",
      "email": "email@exemplo.com",
      "full_name": "Nome Completo",
      "role_in_team": "team_lead",
      "skills": ["Python", "React"],
      "project_interests": ["project-1"],
      "estimated_age": 24,
      "timezone": "America/Sao_Paulo"
    }
  ]
}
```

### 2. Status dos Participantes
Os participantes têm seu status atualizado:
```json
{
  "matchmaking_status": "in_team",
  "assigned_team_id": 1,
  "team_assigned_at": "2025-09-08T..."
}
```

### 3. Console Output & Logs
- Número de participantes processados
- Times femininos criados
- Teams mistos criados
- Estatísticas detalhadas de compatibilidade

### 4. Arquivo JSON de Backup
Gera `teams_output.json` para backup local

## 🧪 Testes e Validação

### Executar Teste Local
```bash
python test_matchmaking.py
```

### Métricas de Qualidade
O sistema monitora:
- **Taxa de aproveitamento**: % de participantes que conseguem formar times
- **Diversidade média**: Número médio de skills diferentes por time
- **Compatibilidade de projetos**: % de overlap de interesses por time
- **Balance de gênero**: Proporção de times femininos criados

## 🔧 Customização

### Ajustar Pesos do Algoritmo
Modifique o dicionário `WEIGHTS` na classe `SpaceAppsMatchmaker`:

```python
self.WEIGHTS = {
    'project_compatibility': 0.35,  # Aumentar importância dos projetos
    'skill_diversity': 0.30,        # Aumentar diversidade
    # ... outros pesos
}
```

### Modificar Tamanhos de Time
```python
self.MAX_TEAM_SIZE = 8  # Aumentar limite máximo
self.MIN_TEAM_SIZE = 4  # Aumentar limite mínimo
```

### Adicionar Novos Critérios
Implemente novos métodos de scoring seguindo o padrão:
```python
def calculate_new_criteria(self, candidate: Dict, team: List[Dict]) -> float:
    # Lógica de compatibilidade
    return score  # 0.0 to 1.0
```

## 🚨 Tratamento de Casos Especiais

### Participantes Isolados
- Participantes com perfis muito específicos que não conseguem formar teams
- Sistema tenta relaxar critérios progressivamente
- Logs alertam sobre participantes não alocados

### Times Femininos Insuficientes
- Se houver poucas mulheres para formar times completos
- Sistema tenta formar times menores quando possível
- Relata estatísticas de aproveitamento

### Conflitos de Idade
- Separação rigorosa entre menores e maiores de 18
- Estimativa de idade baseada no nível educacional
- Validação automática para evitar conflitos

## 📊 Monitoramento e Logs

O sistema gera logs detalhados em diferentes níveis:
- **INFO**: Progresso geral e estatísticas
- **DEBUG**: Detalhes de scoring e decisões
- **ERROR**: Problemas de conexão ou dados

## 🤝 Contribuições

Para contribuir com melhorias:

1. Fork do repositório
2. Crie uma branch para sua feature
3. Implemente testes para novos critérios
4. Submeta um Pull Request

## 📄 Licença

Este projeto é desenvolvido para o NASA Space Apps Challenge e está disponível sob licença MIT.

---

**Desenvolvido com ❤️ para o NASA Space Apps Challenge 2025**