import logging
import os

from modules.catalog_service import CatalogPipelineService
from modules.config import load_client_config, load_environment, validate_runtime_requirements
from modules.repository import AutomationRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_pipeline() -> None:
    load_environment()

    config_path = os.path.join("clients", "client_foxxi.json")
    if not os.path.exists(config_path):
        logger.error(f"Config file not found: {config_path}")
        return

    config = load_client_config(config_path)

    runtime_errors = validate_runtime_requirements(config)
    for error in runtime_errors:
        logger.warning(error)

    logger.info(f"Loaded config for client: {config.client_id}")
    repository = AutomationRepository(config.database_path)
    service = CatalogPipelineService(config, repository=repository)
    summary = service.run()
    logger.info(f"Pipeline summary: {summary}")


if __name__ == "__main__":
    run_pipeline()
