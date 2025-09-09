import numpy as np
import pandas as pd
from pymongo import MongoClient
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import LabelEncoder
from datetime import datetime
import logging
from typing import List, Dict, Any
import random
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SpaceAppsMatchmaker:
    def __init__(self, connection_string: str):
        """
        Inicializa o sistema de matchmaking do NASA Space Apps Challenge
        """
        self.client = MongoClient(connection_string)
        self.db = self.client['nasa-spaceapps-matchmaking']
        self.collection = self.db['participantprofiledocuments']
        
        # Configurações do matchmaking
        self.MAX_TEAM_SIZE = 6
        self.MIN_TEAM_SIZE = 3
        
        # Pesos para os critérios de matchmaking
        self.WEIGHTS = {
            'project_compatibility': 0.30,
            'skill_diversity': 0.25,
            'area_diversity': 0.15,
            'timezone_compatibility': 0.10,
            'communication_style': 0.05,
            'work_style': 0.05,
            'experience_level': 0.05,
            'availability_overlap': 0.05
        }
    
    def fetch_participants(self) -> List[Dict]:
        """
        Busca todos os participantes com perfis completos da base de dados
        """
        participants = list(self.collection.find({
            'isComplete': True
        }))
        logger.info(f"Encontrados {len(participants)} participantes com perfis completos")
        return participants
    
    def calculate_age(self, education: str) -> int:
        """
        Estima idade baseada no nível de educação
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
    
    def can_be_teammates(self, person1: Dict, person2: Dict) -> bool:
        """
        Verifica se duas pessoas podem estar no mesmo time baseado nas regras obrigatórias
        """
        age1 = self.calculate_age(person1['education'])
        age2 = self.calculate_age(person2['education'])
        
        # Regra: menores de 18 não podem ficar com maiores de 18
        if (age1 < 18 and age2 >= 18) or (age2 < 18 and age1 >= 18):
            return False
        
        return True
    
    def is_female_only_preferred(self, person: Dict) -> bool:
        """
        Verifica se a pessoa prefere times apenas femininos
        """
        return person.get('preferences', {}).get('prefersFemaleOnlyTeam', False)
    
    def calculate_project_compatibility(self, person1: Dict, person2: Dict) -> float:
        """
        Calcula compatibilidade de projetos entre duas pessoas
        """
        projects1 = set(person1.get('preferences', {}).get('projectType', []))
        projects2 = set(person2.get('preferences', {}).get('projectType', []))
        
        if not projects1 or not projects2:
            return 0.0
        
        intersection = len(projects1.intersection(projects2))
        union = len(projects1.union(projects2))
        
        return intersection / union if union > 0 else 0.0
    
    def calculate_skill_diversity(self, team_skills: List[str], new_person_skills: List[str]) -> float:
        """
        Calcula o score de diversidade de skills ao adicionar uma nova pessoa
        """
        current_skills = set(team_skills)
        new_skills = set(new_person_skills)
        
        unique_new_skills = len(new_skills - current_skills)
        total_new_skills = len(new_skills)
        
        return unique_new_skills / total_new_skills if total_new_skills > 0 else 0.0
    
    def calculate_area_diversity(self, team_areas: List[str], new_person_areas: List[str]) -> float:
        """
        Calcula diversidade de áreas de interesse
        """
        current_areas = set(team_areas)
        new_areas = set(new_person_areas)
        
        unique_areas = len(new_areas - current_areas)
        total_areas = len(new_areas)
        
        return unique_areas / total_areas if total_areas > 0 else 0.0
    
    def calculate_timezone_compatibility(self, person1: Dict, person2: Dict) -> float:
        """
        Calcula compatibilidade de fuso horário
        """
        tz1 = person1.get('availability', {}).get('timezone', '')
        tz2 = person2.get('availability', {}).get('timezone', '')
        
        if tz1 == tz2:
            return 1.0
        
        # Compatibilidade parcial para fusos brasileiros próximos
        brazilian_timezones = {
            'America/Sao_Paulo': 0,
            'America/Fortaleza': 1,
            'America/Recife': 1,
            'America/Manaus': 1
        }
        
        tz1_offset = brazilian_timezones.get(tz1, 0)
        tz2_offset = brazilian_timezones.get(tz2, 0)
        
        diff = abs(tz1_offset - tz2_offset)
        return max(0, 1 - diff * 0.3)
    
    def calculate_communication_compatibility(self, person1: Dict, person2: Dict) -> float:
        """
        Calcula compatibilidade de estilo de comunicação
        """
        style1 = person1.get('preferences', {}).get('communicationStyle', '')
        style2 = person2.get('preferences', {}).get('communicationStyle', '')
        
        # Matriz de compatibilidade
        compatibility_matrix = {
            ('collaborative', 'collaborative'): 1.0,
            ('collaborative', 'supportive'): 0.9,
            ('supportive', 'supportive'): 1.0,
            ('direct', 'direct'): 0.8,
            ('analytical', 'analytical'): 0.9,
            ('mentoring', 'collaborative'): 0.8,
            ('casual', 'collaborative'): 0.7
        }
        
        return compatibility_matrix.get((style1, style2), 0.5)
    
    def calculate_team_score(self, team: List[Dict], candidate: Dict) -> float:
        """
        Calcula o score total de adicionar um candidato ao time
        """
        if not self.can_be_teammates_with_team(candidate, team):
            return 0.0
        
        scores = {}
        
        # Compatibilidade de projeto (média com todos os membros)
        project_scores = [self.calculate_project_compatibility(candidate, member) for member in team]
        scores['project_compatibility'] = np.mean(project_scores) if project_scores else 0
        
        # Diversidade de skills
        team_skills = []
        for member in team:
            team_skills.extend(member.get('skills', []))
        scores['skill_diversity'] = self.calculate_skill_diversity(team_skills, candidate.get('skills', []))
        
        # Diversidade de áreas
        team_areas = []
        for member in team:
            team_areas.extend(member.get('preferences', {}).get('projectAreasOfInterest', []))
        scores['area_diversity'] = self.calculate_area_diversity(team_areas, 
                                                               candidate.get('preferences', {}).get('projectAreasOfInterest', []))
        
        # Compatibilidade de fuso horário (média)
        timezone_scores = [self.calculate_timezone_compatibility(candidate, member) for member in team]
        scores['timezone_compatibility'] = np.mean(timezone_scores) if timezone_scores else 0
        
        # Compatibilidade de comunicação (média)
        comm_scores = [self.calculate_communication_compatibility(candidate, member) for member in team]
        scores['communication_style'] = np.mean(comm_scores) if comm_scores else 0
        
        # Work style compatibility
        scores['work_style'] = self.calculate_work_style_compatibility(candidate, team)
        
        # Experience level balance
        scores['experience_level'] = self.calculate_experience_balance(candidate, team)
        
        # Availability overlap
        scores['availability_overlap'] = self.calculate_availability_overlap(candidate, team)
        
        # Cálculo do score final ponderado
        final_score = sum(scores[key] * self.WEIGHTS[key] for key in scores)
        
        return final_score
    
    def calculate_work_style_compatibility(self, candidate: Dict, team: List[Dict]) -> float:
        """
        Calcula compatibilidade de estilo de trabalho
        """
        candidate_style = candidate.get('preferences', {}).get('workStyle', '')
        team_styles = [member.get('preferences', {}).get('workStyle', '') for member in team]
        
        # Times precisam de diversidade de estilos de trabalho
        leader_count = team_styles.count('leader') + (1 if candidate_style == 'leader' else 0)
        advisor_count = team_styles.count('advisor') + (1 if candidate_style == 'advisor' else 0)
        
        # Penalizar muitos líderes
        if leader_count > 2:
            return 0.3
        
        # Recompensar diversidade
        unique_styles = len(set(team_styles + [candidate_style]))
        return min(1.0, unique_styles / 4.0)
    
    def calculate_experience_balance(self, candidate: Dict, team: List[Dict]) -> float:
        """
        Calcula balance de níveis de experiência
        """
        candidate_level = candidate.get('expertiseLevel', 'beginner')
        team_levels = [member.get('expertiseLevel', 'beginner') for member in team]
        
        level_weights = {'beginner': 1, 'intermediate': 2, 'expert': 3}
        
        candidate_weight = level_weights.get(candidate_level, 1)
        team_weights = [level_weights.get(level, 1) for level in team_levels]
        
        # Buscar balance (ideal é ter mix de níveis)
        avg_current = np.mean(team_weights) if team_weights else 1
        new_avg = np.mean(team_weights + [candidate_weight])
        
        # Recompensar movimento em direção ao balance ideal (2.0)
        ideal = 2.0
        current_distance = abs(avg_current - ideal)
        new_distance = abs(new_avg - ideal)
        
        if new_distance < current_distance:
            return 0.8
        elif new_distance == current_distance:
            return 0.6
        else:
            return 0.4
    
    def calculate_availability_overlap(self, candidate: Dict, team: List[Dict]) -> float:
        """
        Calcula sobreposição de disponibilidade
        """
        candidate_dates = set(candidate.get('availability', {}).get('availableDates', []))
        
        overlaps = []
        for member in team:
            member_dates = set(member.get('availability', {}).get('availableDates', []))
            if member_dates and candidate_dates:
                overlap = len(candidate_dates.intersection(member_dates)) / len(candidate_dates.union(member_dates))
                overlaps.append(overlap)
        
        return np.mean(overlaps) if overlaps else 0.5
    
    def can_be_teammates_with_team(self, candidate: Dict, team: List[Dict]) -> bool:
        """
        Verifica se um candidato pode ser adicionado ao time
        """
        for member in team:
            if not self.can_be_teammates(candidate, member):
                return False
        return True
    
    def create_female_only_teams(self, participants: List[Dict]) -> tuple[List[List[Dict]], List[Dict]]:
        """
        Cria o máximo número de times 100% femininos possível
        """
        female_only_participants = [p for p in participants if self.is_female_only_preferred(p)]
        female_teams = []
        used_participants = set()
        
        logger.info(f"Encontradas {len(female_only_participants)} participantes que preferem times femininos")
        
        # Ordena por score de compatibilidade geral
        female_only_participants.sort(key=lambda x: len(x.get('skills', [])), reverse=True)
        
        for participant in female_only_participants:
            if participant['email'] in used_participants:
                continue
                
            # Inicia novo time feminino
            team = [participant]
            used_participants.add(participant['email'])
            
            # Adiciona membros ao time
            for candidate in female_only_participants:
                if (candidate['email'] not in used_participants and 
                    len(team) < self.MAX_TEAM_SIZE and
                    self.can_be_teammates_with_team(candidate, team)):
                    
                    score = self.calculate_team_score(team, candidate)
                    if score > 0.3:  # Threshold mínimo
                        team.append(candidate)
                        used_participants.add(candidate['email'])
            
            if len(team) >= self.MIN_TEAM_SIZE:
                female_teams.append(team)
                logger.info(f"Criado time feminino com {len(team)} membros")
        
        # Remove participantes usados da lista geral
        remaining_participants = [p for p in participants if p['email'] not in used_participants]
        
        return female_teams, remaining_participants
    
    def create_mixed_teams(self, participants: List[Dict]) -> List[List[Dict]]:
        """
        Cria times mistos com os participantes restantes
        """
        teams = []
        used_participants = set()
        
        # Ordena participantes por diversos critérios para melhor distribuição
        participants.sort(key=lambda x: (
            len(x.get('skills', [])),
            len(x.get('preferences', {}).get('projectType', [])),
            x.get('expertiseLevel', 'beginner') == 'expert'
        ), reverse=True)
        
        for participant in participants:
            if participant['email'] in used_participants:
                continue
                
            # Inicia novo time
            team = [participant]
            used_participants.add(participant['email'])
            
            # Encontra os melhores candidatos para este time
            candidates_with_scores = []
            
            for candidate in participants:
                if (candidate['email'] not in used_participants and
                    self.can_be_teammates_with_team(candidate, team)):
                    
                    score = self.calculate_team_score(team, candidate)
                    if score > 0.2:  # Threshold mínimo mais baixo para teams mistos
                        candidates_with_scores.append((candidate, score))
            
            # Ordena candidatos por score
            candidates_with_scores.sort(key=lambda x: x[1], reverse=True)
            
            # Adiciona os melhores candidatos ao time
            for candidate, score in candidates_with_scores:
                if len(team) >= self.MAX_TEAM_SIZE:
                    break
                    
                team.append(candidate)
                used_participants.add(candidate['email'])
                
                # Recalcula candidatos restantes para o novo time
                remaining_candidates = [(c, s) for c, s in candidates_with_scores 
                                     if c['email'] not in used_participants and
                                     self.can_be_teammates_with_team(c, team)]
                
                if remaining_candidates:
                    # Re-score com o time atualizado
                    rescored = [(c, self.calculate_team_score(team, c)) for c, _ in remaining_candidates]
                    candidates_with_scores = [(c, s) for c, s in rescored if s > 0.2]
                    candidates_with_scores.sort(key=lambda x: x[1], reverse=True)
            
            if len(team) >= self.MIN_TEAM_SIZE:
                teams.append(team)
                logger.info(f"Criado time misto com {len(team)} membros")
        
        return teams
    
    def create_teams(self) -> List[List[Dict]]:
        """
        Método principal para criar todos os times
        """
        logger.info("Iniciando processo de matchmaking...")
        
        participants = self.fetch_participants()
        
        # 1. Criar times femininos primeiro
        female_teams, remaining_participants = self.create_female_only_teams(participants)
        
        # 2. Criar times mistos com participantes restantes
        mixed_teams = self.create_mixed_teams(remaining_participants)
        
        all_teams = female_teams + mixed_teams
        
        logger.info(f"Matchmaking concluído:")
        logger.info(f"- {len(female_teams)} times femininos")
        logger.info(f"- {len(mixed_teams)} times mistos")
        logger.info(f"- Total: {len(all_teams)} times")
        
        total_participants = sum(len(team) for team in all_teams)
        logger.info(f"- {total_participants} participantes em times")
        logger.info(f"- {len(participants) - total_participants} participantes sem time")
        
        return all_teams
    
    def print_team_summary(self, teams: List[List[Dict]]):
        """
        Imprime resumo dos times criados
        """
        for i, team in enumerate(teams, 1):
            print(f"\n=== TIME {i} ({len(team)} membros) ===")
            
            # Verifica se é time feminino
            is_female_only = all(self.is_female_only_preferred(member) for member in team)
            if is_female_only:
                print("🚺 TIME FEMININO")
            
            # Mostra membros
            for j, member in enumerate(team, 1):
                age = self.calculate_age(member['education'])
                skills = ', '.join(member.get('skills', [])[:3])
                projects = ', '.join(member.get('preferences', {}).get('projectType', [])[:2])
                
                print(f"{j}. {member['fullName']} ({age} anos)")
                print(f"   📧 {member['email']}")
                print(f"   🎓 {member['education']} - {member.get('expertiseLevel', 'N/A')}")
                print(f"   💡 Skills: {skills}")
                print(f"   🚀 Projetos: {projects}")
                
            # Análise do time
            skills_diversity = len(set(skill for member in team for skill in member.get('skills', [])))
            projects_overlap = len(set(proj for member in team 
                                    for proj in member.get('preferences', {}).get('projectType', [])))
            
            print(f"📊 Diversidade de Skills: {skills_diversity}")
            print(f"🎯 Projetos em comum: {projects_overlap}")

if __name__ == "__main__":
    # Conexão fornecida
    CONNECTION_STRING = "mongodb+srv://ghabryelhenrique_db_user:iTevbpl2GmM2tc2f@cluster0.bnqhryp.mongodb.net/nasa-spaceapps-matchmaking"
    
    try:
        matchmaker = SpaceAppsMatchmaker(CONNECTION_STRING)
        teams = matchmaker.create_teams()
        matchmaker.print_team_summary(teams)
        
    except Exception as e:
        logger.error(f"Erro durante o matchmaking: {e}")