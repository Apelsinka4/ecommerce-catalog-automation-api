from modules.domain import ClientConfig
from modules.repository import AutomationRepository


def test_client_config_is_persisted_and_loaded(tmp_path):
    database_path = tmp_path / "automation.db"
    repository = AutomationRepository(str(database_path))
    config = ClientConfig(
        client_id="demo",
        shop_name="Demo Shop",
        company_name="Demo LLC",
        google_sheet_id="",
        sheet_name_import="Import",
        sheet_name_export="Export",
        github_token="token",
        github_repo="owner/repo",
        database_path=str(database_path),
        import_source="csv",
        import_path="imports/sample_products.csv",
    )

    repository.save_client(config)
    loaded = repository.get_client_config("demo")

    assert loaded is not None
    assert loaded.client_id == "demo"
    assert loaded.github_token == "token"
    assert loaded.import_source == "csv"
    assert loaded.import_path == "imports/sample_products.csv"


def test_pipeline_jobs_track_status_and_summary(tmp_path):
    repository = AutomationRepository(str(tmp_path / "automation.db"))
    repository.upsert_client_from_payload(
        {
            "client_id": "demo",
            "shop_name": "Demo Shop",
            "company_name": "Demo LLC",
            "github_repo": "owner/repo",
            "github_token": "",
        }
    )

    job = repository.create_pipeline_job("demo")
    repository.start_pipeline_job(job["id"])
    repository.finish_pipeline_job(
        job["id"],
        "completed",
        summary={"run_id": 7, "total_products": 3, "generated_products": 3},
    )

    loaded = repository.get_pipeline_job(job["id"])

    assert loaded is not None
    assert loaded["status"] == "completed"
    assert loaded["run_id"] == 7
    assert loaded["summary"]["total_products"] == 3
