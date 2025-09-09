#!/usr/bin/env python3
"""
Script de teste para o algoritmo de matchmaking do NASA Space Apps Challenge
"""

import json
from matchmaking_algorithm import SpaceAppsMatchmaker
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_with_local_data():
    """
    Testa o algoritmo usando os dados locais do arquivo JSON
    """
    logger.info("Testando algoritmo com dados locais...")
    
    try:
        # Carregar dados locais
        with open('nasa-spaceapps-matchmaking.participantprofiledocuments.json', 'r', encoding='utf-8') as f:
            participants_data = json.load(f)
        
        logger.info(f"Carregados {len(participants_data)} participantes do arquivo local")
        
        # Simular o matchmaker (sem conexão MongoDB)
        matchmaker = SpaceAppsMatchmaker("")  # String vazia para teste local
        
        # Filtrar apenas participantes completos
        complete_participants = [p for p in participants_data if p.get('isComplete', False)]
        logger.info(f"Encontrados {len(complete_participants)} participantes com perfis completos")
        
        # Análise dos dados
        analyze_participant_data(complete_participants)
        
        # Executar matchmaking localmente
        female_teams, remaining_participants = matchmaker.create_female_only_teams(complete_participants)
        mixed_teams = matchmaker.create_mixed_teams(remaining_participants)
        
        all_teams = female_teams + mixed_teams
        
        # Mostrar resultados
        print_detailed_results(all_teams, complete_participants)
        
        return all_teams
        
    except FileNotFoundError:
        logger.error("Arquivo de dados não encontrado. Certifique-se de que o arquivo JSON está no diretório.")
        return []
    except Exception as e:
        logger.error(f"Erro durante o teste: {e}")
        return []

def analyze_participant_data(participants):
    """
    Analisa os dados dos participantes para insights
    """
    logger.info("=== ANÁLISE DOS DADOS ===")
    
    # Análise de gênero (baseado em preferência por times femininos)
    female_only_count = sum(1 for p in participants 
                           if p.get('preferences', {}).get('prefersFemaleOnlyTeam', False))
    logger.info(f"Participantes que preferem times femininos: {female_only_count}")
    
    # Análise de idade estimada
    ages = []
    for p in participants:
        education = p.get('education', '')
        age_mapping = {
            'Ensino Médio': 17,
            'Graduando Ensino Superior': 21,
            'Graduação Completa': 24,
            'Pós-graduação': 27,
            'Mestrado': 28,
            'Mestrando': 26,
            'Doutorado': 32,
            'Doutorado Completo': 33
        }
        ages.append(age_mapping.get(education, 25))
    
    under_18 = sum(1 for age in ages if age < 18)
    over_18 = sum(1 for age in ages if age >= 18)
    logger.info(f"Menores de 18: {under_18}, Maiores de 18: {over_18}")
    
    # Análise de projetos
    all_projects = []
    for p in participants:
        projects = p.get('preferences', {}).get('projectType', [])
        all_projects.extend(projects)
    
    project_counts = {}
    for project in all_projects:
        project_counts[project] = project_counts.get(project, 0) + 1
    
    logger.info("Top 5 projetos mais populares:")
    for project, count in sorted(project_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        logger.info(f"  - {project}: {count} interessados")
    
    # Análise de skills
    all_skills = []
    for p in participants:
        skills = p.get('skills', [])
        all_skills.extend(skills)
    
    skill_counts = {}
    for skill in all_skills:
        skill_counts[skill] = skill_counts.get(skill, 0) + 1
    
    logger.info("Top 5 skills mais comuns:")
    for skill, count in sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        logger.info(f"  - {skill}: {count} pessoas")

def print_detailed_results(teams, all_participants):
    """
    Imprime resultados detalhados do matchmaking
    """
    logger.info("\n" + "="*50)
    logger.info("RESULTADOS DO MATCHMAKING")
    logger.info("="*50)
    
    total_in_teams = sum(len(team) for team in teams)
    unmatched = len(all_participants) - total_in_teams
    
    # Estatísticas gerais
    female_teams = [team for team in teams if all(
        member.get('preferences', {}).get('prefersFemaleOnlyTeam', False) for member in team)]
    mixed_teams = [team for team in teams if team not in female_teams]
    
    logger.info(f"📊 ESTATÍSTICAS GERAIS:")
    logger.info(f"   • Total de participantes: {len(all_participants)}")
    logger.info(f"   • Participantes em times: {total_in_teams}")
    logger.info(f"   • Participantes sem time: {unmatched}")
    logger.info(f"   • Total de times criados: {len(teams)}")
    logger.info(f"   • Times femininos: {len(female_teams)}")
    logger.info(f"   • Times mistos: {len(mixed_teams)}")
    logger.info(f"   • Tamanho médio dos times: {total_in_teams/len(teams):.1f}")
    
    # Detalhes dos times
    for i, team in enumerate(teams, 1):
        is_female_only = all(member.get('preferences', {}).get('prefersFemaleOnlyTeam', False) 
                           for member in team)
        
        logger.info(f"\n🚀 TIME {i} ({'FEMININO' if is_female_only else 'MISTO'}) - {len(team)} membros:")
        
        # Análise de compatibilidade do time
        projects = set()
        skills = set()
        areas = set()
        ages = []
        timezones = set()
        
        for j, member in enumerate(team, 1):
            # Dados básicos do membro
            age = calculate_age_from_education(member.get('education', ''))
            ages.append(age)
            
            member_projects = member.get('preferences', {}).get('projectType', [])
            member_skills = member.get('skills', [])
            member_areas = member.get('preferences', {}).get('projectAreasOfInterest', [])
            member_tz = member.get('availability', {}).get('timezone', 'N/A')
            
            projects.update(member_projects)
            skills.update(member_skills)
            areas.update(member_areas)
            timezones.add(member_tz)
            
            # Info do membro
            expertise = member.get('expertiseLevel', 'N/A')
            logger.info(f"   {j}. {member.get('fullName', 'N/A')} ({age} anos, {expertise})")
            logger.info(f"      📧 {member.get('email', 'N/A')}")
            logger.info(f"      🛠️  {', '.join(member_skills[:3])}{'...' if len(member_skills) > 3 else ''}")
        
        # Análise do time
        logger.info(f"   📈 MÉTRICAS DO TIME:")
        logger.info(f"      • Diversidade de skills: {len(skills)} diferentes")
        logger.info(f"      • Projetos em comum: {len(projects)}")
        logger.info(f"      • Áreas de interesse: {len(areas)}")
        logger.info(f"      • Faixa etária: {min(ages)}-{max(ages)} anos")
        logger.info(f"      • Fusos horários: {len(timezones)}")
        
        # Projetos em comum
        if projects:
            logger.info(f"      🎯 Projetos: {', '.join(list(projects)[:2])}{'...' if len(projects) > 2 else ''}")

def calculate_age_from_education(education):
    """Helper function para calcular idade baseada na educação"""
    age_mapping = {
        'Ensino Médio': 17,
        'Graduando Ensino Superior': 21,
        'Graduação Completa': 24,
        'Pós-graduação': 27,
        'Mestrado': 28,
        'Mestrando': 26,
        'Doutorado': 32,
        'Doutorado Completo': 33
    }
    return age_mapping.get(education, 25)

def save_teams_to_file(teams, filename='teams_output.json'):
    """
    Salva os times criados em um arquivo JSON
    """
    teams_data = []
    for i, team in enumerate(teams, 1):
        team_info = {
            'team_id': i,
            'size': len(team),
            'is_female_only': all(member.get('preferences', {}).get('prefersFemaleOnlyTeam', False) 
                                for member in team),
            'members': []
        }
        
        for member in team:
            member_info = {
                'name': member.get('fullName', ''),
                'email': member.get('email', ''),
                'education': member.get('education', ''),
                'expertise_level': member.get('expertiseLevel', ''),
                'skills': member.get('skills', []),
                'project_interests': member.get('preferences', {}).get('projectType', []),
                'area_interests': member.get('preferences', {}).get('projectAreasOfInterest', [])
            }
            team_info['members'].append(member_info)
        
        teams_data.append(team_info)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(teams_data, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Times salvos em {filename}")

if __name__ == "__main__":
    logger.info("🚀 Iniciando teste do algoritmo de matchmaking...")
    
    teams = test_with_local_data()
    
    if teams:
        save_teams_to_file(teams)
        logger.info("\n✅ Teste concluído com sucesso!")
    else:
        logger.error("\n❌ Teste falhou!")