#!/usr/bin/env python3
"""
Script para visualizar e consultar os times salvos no MongoDB
"""

from pymongo import MongoClient
import json
import logging
from datetime import datetime
from typing import List, Dict, Any

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TeamViewer:
    def __init__(self, connection_string: str):
        """
        Inicializa o visualizador de times
        """
        self.client = MongoClient(connection_string)
        self.db = self.client['nasa-spaceapps-matchmaking']
        self.teams_collection = self.db['teams']
        self.participants_collection = self.db['participantprofiledocuments']
    
    def get_all_teams(self) -> List[Dict]:
        """
        Recupera todos os times do MongoDB
        """
        teams = list(self.teams_collection.find().sort('team_id', 1))
        logger.info(f"📚 Encontrados {len(teams)} times no banco de dados")
        return teams
    
    def get_team_by_id(self, team_id: int) -> Dict:
        """
        Recupera um time específico pelo ID
        """
        team = self.teams_collection.find_one({'team_id': team_id})
        if team:
            logger.info(f"🎯 Time {team_id} encontrado")
        else:
            logger.warning(f"⚠️ Time {team_id} não encontrado")
        return team
    
    def get_female_teams(self) -> List[Dict]:
        """
        Recupera apenas os times femininos
        """
        teams = list(self.teams_collection.find({'is_female_only': True}).sort('team_id', 1))
        logger.info(f"🚺 Encontrados {len(teams)} times femininos")
        return teams
    
    def get_teams_by_project(self, project_name: str) -> List[Dict]:
        """
        Recupera times interessados em um projeto específico
        """
        teams = list(self.teams_collection.find({
            'statistics.project_compatibility.common_projects': {'$in': [project_name]}
        }))
        logger.info(f"🚀 Encontrados {len(teams)} times interessados em '{project_name}'")
        return teams
    
    def display_team_summary(self, teams: List[Dict]):
        """
        Exibe resumo dos times
        """
        if not teams:
            logger.info("📭 Nenhum time para exibir")
            return
        
        print("\n" + "="*80)
        print("📊 RESUMO DOS TIMES")
        print("="*80)
        
        # Estatísticas gerais
        total_teams = len(teams)
        female_teams = sum(1 for team in teams if team.get('is_female_only', False))
        total_members = sum(team.get('size', 0) for team in teams)
        
        print(f"📈 ESTATÍSTICAS:")
        print(f"   • Total de times: {total_teams}")
        print(f"   • Times femininos: {female_teams}")
        print(f"   • Times mistos: {total_teams - female_teams}")
        print(f"   • Total de membros: {total_members}")
        print(f"   • Média de membros por time: {total_members/total_teams:.1f}")
        
        print(f"\n📋 LISTA DE TIMES:")
        for team in teams:
            team_type = "🚺 FEMININO" if team.get('is_female_only') else "🤝 MISTO"
            compatibility = team.get('statistics', {}).get('project_compatibility', {}).get('compatibility_score', 0)
            skill_diversity = team.get('statistics', {}).get('skill_diversity', {}).get('diversity_ratio', 0)
            
            print(f"   {team['team_id']:3d}. {team.get('team_name', 'N/A')} - {team.get('size', 0)} membros {team_type}")
            print(f"        📊 Compatibilidade: {compatibility:.2f} | Diversidade Skills: {skill_diversity:.2f}")
    
    def display_team_details(self, team: Dict):
        """
        Exibe detalhes completos de um time
        """
        if not team:
            print("❌ Time não encontrado")
            return
        
        print("\n" + "="*100)
        print(f"🏆 DETALHES DO {team.get('team_name', 'Time')}")
        print("="*100)
        
        # Informações básicas
        team_type = "🚺 TIME FEMININO" if team.get('is_female_only') else "🤝 TIME MISTO"
        print(f"📋 INFORMAÇÕES BÁSICAS:")
        print(f"   • ID: {team.get('team_id')}")
        print(f"   • Nome: {team.get('team_name')}")
        print(f"   • Tipo: {team_type}")
        print(f"   • Tamanho: {team.get('size')} membros")
        print(f"   • Status: {team.get('status')}")
        print(f"   • Criado em: {team.get('created_at')}")
        
        # Estatísticas
        stats = team.get('statistics', {})
        if stats:
            print(f"\n📊 ESTATÍSTICAS DO TIME:")
            
            # Skills
            skill_stats = stats.get('skill_diversity', {})
            print(f"   🛠️  SKILLS:")
            print(f"      • Total de skills: {skill_stats.get('total_skills', 0)}")
            print(f"      • Skills únicas: {skill_stats.get('unique_skills', 0)}")
            print(f"      • Taxa de diversidade: {skill_stats.get('diversity_ratio', 0):.2f}")
            
            top_skills = skill_stats.get('top_skills', [])
            if top_skills:
                print(f"      • Top skills: {', '.join([s['item'] for s in top_skills[:3]])}")
            
            # Projetos
            project_stats = stats.get('project_compatibility', {})
            print(f"   🚀 PROJETOS:")
            print(f"      • Compatibilidade: {project_stats.get('compatibility_score', 0):.2f}")
            print(f"      • Projetos em comum: {len(project_stats.get('common_projects', []))}")
            if project_stats.get('common_projects'):
                print(f"      • Lista: {', '.join(project_stats['common_projects'][:2])}{'...' if len(project_stats['common_projects']) > 2 else ''}")
            
            # Demografia
            demo_stats = stats.get('demographics', {})
            print(f"   👥 DEMOGRAFIA:")
            print(f"      • Faixa etária: {demo_stats.get('age_range', 'N/A')}")
            print(f"      • Idade média: {demo_stats.get('avg_age', 0):.1f} anos")
            
            exp_dist = demo_stats.get('experience_distribution', {})
            print(f"      • Experiência: {exp_dist.get('beginner', 0)} iniciantes, {exp_dist.get('intermediate', 0)} intermediários, {exp_dist.get('expert', 0)} experts")
            
            # Logística
            logistics = stats.get('logistics', {})
            print(f"   🌍 LOGÍSTICA:")
            print(f"      • Fuso principal: {logistics.get('primary_timezone', 'N/A')}")
            print(f"      • Diversidade de fusos: {logistics.get('timezone_diversity', 0)}")
        
        # Membros
        members = team.get('members', [])
        print(f"\n👥 MEMBROS ({len(members)}):")
        for i, member in enumerate(members, 1):
            print(f"   {i}. {member.get('full_name', 'N/A')} ({member.get('role_in_team', 'member')})")
            print(f"      📧 {member.get('email', 'N/A')}")
            print(f"      🎓 {member.get('education', 'N/A')} - {member.get('expertise_level', 'N/A')} ({member.get('estimated_age', 'N/A')} anos)")
            print(f"      🌍 {member.get('timezone', 'N/A')} | {member.get('hours_per_week', 0)}h/semana")
            
            skills = member.get('skills', [])
            if skills:
                print(f"      🛠️  {', '.join(skills[:4])}{'...' if len(skills) > 4 else ''}")
            
            projects = member.get('project_interests', [])
            if projects:
                print(f"      🚀 {', '.join(projects[:2])}{'...' if len(projects) > 2 else ''}")
            print()
    
    def export_teams_to_json(self, filename: str = 'exported_teams.json'):
        """
        Exporta todos os times para um arquivo JSON
        """
        try:
            teams = self.get_all_teams()
            
            # Converter ObjectId para string para serialização JSON
            for team in teams:
                if '_id' in team:
                    team['_id'] = str(team['_id'])
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(teams, f, indent=2, ensure_ascii=False, default=str)
            
            logger.info(f"📄 {len(teams)} times exportados para {filename}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao exportar times: {e}")
            return False
    
    def get_statistics_summary(self) -> Dict:
        """
        Retorna estatísticas resumidas dos times
        """
        teams = self.get_all_teams()
        if not teams:
            return {}
        
        # Calcular estatísticas
        total_teams = len(teams)
        female_teams = sum(1 for team in teams if team.get('is_female_only', False))
        total_participants = sum(team.get('size', 0) for team in teams)
        
        # Distribuição de tamanhos
        sizes = [team.get('size', 0) for team in teams]
        size_distribution = {}
        for size in sizes:
            size_distribution[size] = size_distribution.get(size, 0) + 1
        
        # Top projetos
        all_projects = []
        for team in teams:
            projects = team.get('statistics', {}).get('project_compatibility', {}).get('common_projects', [])
            all_projects.extend(projects)
        
        project_counts = {}
        for project in all_projects:
            project_counts[project] = project_counts.get(project, 0) + 1
        
        top_projects = sorted(project_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Compatibilidade média
        compatibilities = []
        for team in teams:
            comp = team.get('statistics', {}).get('project_compatibility', {}).get('compatibility_score', 0)
            if comp > 0:
                compatibilities.append(comp)
        
        avg_compatibility = sum(compatibilities) / len(compatibilities) if compatibilities else 0
        
        return {
            'total_teams': total_teams,
            'female_teams': female_teams,
            'mixed_teams': total_teams - female_teams,
            'total_participants': total_participants,
            'avg_team_size': total_participants / total_teams if total_teams > 0 else 0,
            'size_distribution': size_distribution,
            'top_projects': top_projects,
            'avg_compatibility': avg_compatibility,
            'teams_with_high_compatibility': sum(1 for c in compatibilities if c > 0.7)
        }
    
    def print_statistics_summary(self):
        """
        Imprime estatísticas resumidas
        """
        stats = self.get_statistics_summary()
        if not stats:
            print("📭 Nenhuma estatística disponível")
            return
        
        print("\n" + "="*60)
        print("📈 ESTATÍSTICAS RESUMIDAS DOS TIMES")
        print("="*60)
        
        print(f"🏆 GERAL:")
        print(f"   • Total de times: {stats['total_teams']}")
        print(f"   • Times femininos: {stats['female_teams']}")
        print(f"   • Times mistos: {stats['mixed_teams']}")
        print(f"   • Total de participantes: {stats['total_participants']}")
        print(f"   • Tamanho médio: {stats['avg_team_size']:.1f}")
        print(f"   • Compatibilidade média: {stats['avg_compatibility']:.2f}")
        print(f"   • Times alta compatibilidade (>0.7): {stats['teams_with_high_compatibility']}")
        
        print(f"\n📏 DISTRIBUIÇÃO DE TAMANHOS:")
        for size, count in sorted(stats['size_distribution'].items()):
            print(f"   • {size} membros: {count} times")
        
        print(f"\n🚀 TOP 5 PROJETOS:")
        for project, count in stats['top_projects'][:5]:
            print(f"   • {project}: {count} times")

def main():
    """
    Menu interativo para visualizar teams
    """
    CONNECTION_STRING = "mongodb+srv://ghabryelhenrique_db_user:iTevbpl2GmM2tc2f@cluster0.bnqhryp.mongodb.net/nasa-spaceapps-matchmaking"
    
    try:
        viewer = TeamViewer(CONNECTION_STRING)
        
        while True:
            print("\n" + "="*50)
            print("🚀 VISUALIZADOR DE TIMES - NASA SPACE APPS")
            print("="*50)
            print("1. 📊 Ver estatísticas resumidas")
            print("2. 📋 Listar todos os teams")
            print("3. 🎯 Ver detalhes de um time específico")
            print("4. 🚺 Ver apenas times femininos")
            print("5. 🔍 Buscar times por projeto")
            print("6. 📄 Exportar teams para JSON")
            print("0. ❌ Sair")
            
            choice = input("\n➡️  Escolha uma opção: ").strip()
            
            if choice == '1':
                viewer.print_statistics_summary()
            
            elif choice == '2':
                teams = viewer.get_all_teams()
                viewer.display_team_summary(teams)
            
            elif choice == '3':
                team_id = input("Digite o ID do time: ").strip()
                try:
                    team_id = int(team_id)
                    team = viewer.get_team_by_id(team_id)
                    viewer.display_team_details(team)
                except ValueError:
                    print("❌ ID inválido! Digite um número.")
            
            elif choice == '4':
                teams = viewer.get_female_teams()
                viewer.display_team_summary(teams)
            
            elif choice == '5':
                project = input("Digite o nome do projeto: ").strip()
                teams = viewer.get_teams_by_project(project)
                viewer.display_team_summary(teams)
            
            elif choice == '6':
                filename = input("Nome do arquivo (ex: teams.json): ").strip() or 'exported_teams.json'
                viewer.export_teams_to_json(filename)
            
            elif choice == '0':
                print("👋 Até logo!")
                break
            
            else:
                print("❌ Opção inválida!")
                
    except Exception as e:
        logger.error(f"❌ Erro no visualizador: {e}")

if __name__ == "__main__":
    main()