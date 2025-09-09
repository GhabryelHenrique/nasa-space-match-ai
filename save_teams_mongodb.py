#!/usr/bin/env python3
"""
Script para salvar os times gerados no MongoDB
"""

import json
from pymongo import MongoClient
from datetime import datetime
import logging
from typing import List, Dict, Any
from matchmaking_algorithm import SpaceAppsMatchmaker

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TeamSaver:
    def __init__(self, connection_string: str):
        """
        Inicializa o salvador de times
        """
        self.client = MongoClient(connection_string)
        self.db = self.client['nasa-spaceapps-matchmaking']
        self.teams_collection = self.db['teams']
        self.participants_collection = self.db['participantprofiledocuments']
        
    def save_teams_to_mongodb(self, teams: List[List[Dict]]) -> bool:
        """
        Salva os times no MongoDB
        """
        try:
            # Limpar coleção de teams existente (opcional)
            logger.info("Limpando coleção de teams existente...")
            self.teams_collection.delete_many({})
            
            teams_data = []
            timestamp = datetime.utcnow()
            
            for i, team in enumerate(teams, 1):
                # Determinar se é time feminino
                is_female_only = all(
                    member.get('preferences', {}).get('prefersFemaleOnlyTeam', False) 
                    for member in team
                )
                
                # Calcular estatísticas do time
                team_stats = self.calculate_team_statistics(team)
                
                # Estrutura do documento do time
                team_doc = {
                    'team_id': i,
                    'team_name': f"Team {i:03d}",
                    'size': len(team),
                    'is_female_only': is_female_only,
                    'team_type': 'female_only' if is_female_only else 'mixed',
                    'created_at': timestamp,
                    'status': 'active',
                    'statistics': team_stats,
                    'members': []
                }
                
                # Adicionar membros
                for j, member in enumerate(team):
                    member_info = {
                        'member_id': j + 1,
                        'participant_object_id': member.get('_id', {}).get('$oid', ''),
                        'email': member.get('email', ''),
                        'full_name': member.get('fullName', ''),
                        'education': member.get('education', ''),
                        'expertise_level': member.get('expertiseLevel', ''),
                        'estimated_age': self.calculate_age_from_education(member.get('education', '')),
                        'skills': member.get('skills', []),
                        'languages': member.get('languages', []),
                        'timezone': member.get('availability', {}).get('timezone', ''),
                        'hours_per_week': member.get('availability', {}).get('hoursPerWeek', 0),
                        'preferred_working_hours': member.get('availability', {}).get('preferredWorkingHours', ''),
                        'available_dates': member.get('availability', {}).get('availableDates', []),
                        'project_interests': member.get('preferences', {}).get('projectType', []),
                        'area_interests': member.get('preferences', {}).get('projectAreasOfInterest', []),
                        'communication_style': member.get('preferences', {}).get('communicationStyle', ''),
                        'work_style': member.get('preferences', {}).get('workStyle', ''),
                        'participation_goals': member.get('participationGoals', []),
                        'challenges_interests': member.get('challengesInterests', []),
                        'role_in_team': self.determine_team_role(member, j),
                        'joined_at': timestamp
                    }
                    team_doc['members'].append(member_info)
                
                teams_data.append(team_doc)
            
            # Inserir todos os teams no MongoDB
            if teams_data:
                result = self.teams_collection.insert_many(teams_data)
                logger.info(f"✅ {len(result.inserted_ids)} times salvos no MongoDB com sucesso!")
                
                # Atualizar status dos participantes
                self.update_participant_status(teams)
                
                # Gerar relatório
                self.generate_team_report(teams_data)
                
                return True
            else:
                logger.warning("Nenhum time para salvar")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro ao salvar times no MongoDB: {e}")
            return False
    
    def calculate_team_statistics(self, team: List[Dict]) -> Dict:
        """
        Calcula estatísticas detalhadas do time
        """
        if not team:
            return {}
        
        # Coletar dados para análise
        all_skills = []
        all_projects = []
        all_areas = []
        ages = []
        timezones = []
        experience_levels = []
        
        for member in team:
            all_skills.extend(member.get('skills', []))
            all_projects.extend(member.get('preferences', {}).get('projectType', []))
            all_areas.extend(member.get('preferences', {}).get('projectAreasOfInterest', []))
            ages.append(self.calculate_age_from_education(member.get('education', '')))
            timezones.append(member.get('availability', {}).get('timezone', ''))
            experience_levels.append(member.get('expertiseLevel', 'beginner'))
        
        # Calcular estatísticas
        unique_skills = list(set(all_skills))
        common_projects = list(set(all_projects))
        unique_areas = list(set(all_areas))
        unique_timezones = list(set(timezones))
        
        # Distribuição de experiência
        exp_distribution = {
            'beginner': experience_levels.count('beginner'),
            'intermediate': experience_levels.count('intermediate'),
            'expert': experience_levels.count('expert')
        }
        
        # Compatibilidade de projeto (Jaccard similarity)
        project_compatibility = self.calculate_project_compatibility_score(team)
        
        return {
            'skill_diversity': {
                'total_skills': len(all_skills),
                'unique_skills': len(unique_skills),
                'diversity_ratio': len(unique_skills) / max(len(all_skills), 1),
                'top_skills': self.get_top_items(all_skills, 5)
            },
            'project_compatibility': {
                'common_projects': common_projects,
                'compatibility_score': project_compatibility,
                'project_count': len(common_projects)
            },
            'area_diversity': {
                'unique_areas': unique_areas,
                'area_count': len(unique_areas)
            },
            'demographics': {
                'age_range': f"{min(ages)}-{max(ages)}" if ages else "N/A",
                'avg_age': sum(ages) / len(ages) if ages else 0,
                'experience_distribution': exp_distribution
            },
            'logistics': {
                'timezone_diversity': len(unique_timezones),
                'primary_timezone': max(set(timezones), key=timezones.count) if timezones else "N/A",
                'timezone_list': unique_timezones
            }
        }
    
    def calculate_project_compatibility_score(self, team: List[Dict]) -> float:
        """
        Calcula score de compatibilidade de projetos usando Jaccard similarity
        """
        if len(team) < 2:
            return 1.0
        
        project_sets = []
        for member in team:
            projects = set(member.get('preferences', {}).get('projectType', []))
            if projects:
                project_sets.append(projects)
        
        if not project_sets:
            return 0.0
        
        # Calcular Jaccard similarity média entre todos os pares
        total_similarity = 0
        pair_count = 0
        
        for i in range(len(project_sets)):
            for j in range(i + 1, len(project_sets)):
                intersection = len(project_sets[i].intersection(project_sets[j]))
                union = len(project_sets[i].union(project_sets[j]))
                similarity = intersection / union if union > 0 else 0
                total_similarity += similarity
                pair_count += 1
        
        return total_similarity / pair_count if pair_count > 0 else 0.0
    
    def get_top_items(self, items: List[str], limit: int = 5) -> List[Dict]:
        """
        Retorna os itens mais comuns com suas contagens
        """
        item_counts = {}
        for item in items:
            item_counts[item] = item_counts.get(item, 0) + 1
        
        sorted_items = sorted(item_counts.items(), key=lambda x: x[1], reverse=True)
        return [{'item': item, 'count': count} for item, count in sorted_items[:limit]]
    
    def determine_team_role(self, member: Dict, position: int) -> str:
        """
        Determina o papel do membro no time
        """
        work_style = member.get('preferences', {}).get('workStyle', '')
        expertise = member.get('expertiseLevel', '')
        
        # Lógica para determinar papel
        if position == 0:  # Primeiro membro (fundador do time)
            return 'team_lead'
        elif work_style == 'leader' or work_style == 'advisor':
            return 'co_lead' if expertise == 'expert' else 'mentor'
        elif work_style == 'independent':
            return 'specialist'
        elif work_style == 'collaborator' or work_style == 'contributor':
            return 'contributor'
        else:
            return 'member'
    
    def calculate_age_from_education(self, education: str) -> int:
        """
        Calcula idade estimada baseada na educação
        """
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
    
    def update_participant_status(self, teams: List[List[Dict]]):
        """
        Atualiza o status dos participantes que foram colocados em times
        """
        try:
            # Coletar emails de todos os participantes em times
            participants_in_teams = set()
            team_assignments = {}
            
            for i, team in enumerate(teams, 1):
                for member in team:
                    email = member.get('email', '')
                    if email:
                        participants_in_teams.add(email)
                        team_assignments[email] = i
            
            # Atualizar status para "em time"
            for email in participants_in_teams:
                self.participants_collection.update_one(
                    {'email': email},
                    {
                        '$set': {
                            'matchmaking_status': 'in_team',
                            'assigned_team_id': team_assignments[email],
                            'team_assigned_at': datetime.utcnow()
                        }
                    }
                )
            
            # Atualizar status para participantes sem time
            unmatched_result = self.participants_collection.update_many(
                {
                    'isComplete': True,
                    'email': {'$nin': list(participants_in_teams)}
                },
                {
                    '$set': {
                        'matchmaking_status': 'unmatched',
                        'matchmaking_attempted_at': datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"✅ Status atualizado: {len(participants_in_teams)} em times, {unmatched_result.modified_count} sem time")
            
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar status dos participantes: {e}")
    
    def generate_team_report(self, teams_data: List[Dict]):
        """
        Gera relatório detalhado dos times criados
        """
        logger.info("\n" + "="*60)
        logger.info("📊 RELATÓRIO DE TIMES SALVOS NO MONGODB")
        logger.info("="*60)
        
        # Estatísticas gerais
        total_teams = len(teams_data)
        female_teams = sum(1 for team in teams_data if team['is_female_only'])
        mixed_teams = total_teams - female_teams
        total_participants = sum(team['size'] for team in teams_data)
        
        logger.info(f"📈 ESTATÍSTICAS GERAIS:")
        logger.info(f"   • Total de times: {total_teams}")
        logger.info(f"   • Times femininos: {female_teams}")
        logger.info(f"   • Times mistos: {mixed_teams}")
        logger.info(f"   • Total de participantes: {total_participants}")
        logger.info(f"   • Tamanho médio dos times: {total_participants/total_teams:.1f}")
        
        # Top projetos
        all_projects = []
        for team in teams_data:
            all_projects.extend(team['statistics']['project_compatibility']['common_projects'])
        
        if all_projects:
            project_counts = {}
            for project in all_projects:
                project_counts[project] = project_counts.get(project, 0) + 1
            
            logger.info(f"\n🎯 TOP 5 PROJETOS:")
            for project, count in sorted(project_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                logger.info(f"   • {project}: {count} times")
        
        # Distribuição de tamanhos
        size_distribution = {}
        for team in teams_data:
            size = team['size']
            size_distribution[size] = size_distribution.get(size, 0) + 1
        
        logger.info(f"\n📏 DISTRIBUIÇÃO DE TAMANHOS:")
        for size, count in sorted(size_distribution.items()):
            logger.info(f"   • {size} membros: {count} times")
        
        logger.info(f"\n✅ Todos os {total_teams} times foram salvos na coleção 'teams'")

def main():
    """
    Função principal para executar o processo completo
    """
    CONNECTION_STRING = "mongodb+srv://ghabryelhenrique_db_user:iTevbpl2GmM2tc2f@cluster0.bnqhryp.mongodb.net/nasa-spaceapps-matchmaking"
    
    try:
        logger.info("🚀 Iniciando processo de matchmaking e salvamento...")
        
        # 1. Criar times usando o algoritmo
        matchmaker = SpaceAppsMatchmaker(CONNECTION_STRING)
        teams = matchmaker.create_teams()
        
        if not teams:
            logger.error("❌ Nenhum time foi criado pelo algoritmo!")
            return
        
        # 2. Salvar teams no MongoDB
        saver = TeamSaver(CONNECTION_STRING)
        success = saver.save_teams_to_mongodb(teams)
        
        if success:
            logger.info("✅ Processo concluído com sucesso!")
            logger.info(f"📚 Coleções atualizadas:")
            logger.info(f"   • 'teams' - {len(teams)} novos times")
            logger.info(f"   • 'participantprofiledocuments' - status atualizados")
        else:
            logger.error("❌ Falha ao salvar times no MongoDB!")
            
    except Exception as e:
        logger.error(f"❌ Erro durante o processo: {e}")

if __name__ == "__main__":
    main()