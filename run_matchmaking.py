#!/usr/bin/env python3
"""
Script principal para executar o processo completo de matchmaking
"""

import logging
import sys
from save_teams_mongodb import main as save_teams_main

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    """
    Executa o processo completo de matchmaking e salvamento
    """
    try:
        logger.info("🚀 Iniciando Sistema de Matchmaking NASA Space Apps Challenge")
        logger.info("="*70)
        
        # Executa o processo completo
        save_teams_main()
        
        logger.info("="*70)
        logger.info("✅ Processo de matchmaking concluído com sucesso!")
        logger.info("📚 Para visualizar os times criados, execute:")
        logger.info("   python view_teams_mongodb.py")
        
    except KeyboardInterrupt:
        logger.info("\n⏹️  Processo interrompido pelo usuário")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Erro durante o processo: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()