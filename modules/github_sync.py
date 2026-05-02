import logging

from github import Github
from github.GithubException import GithubException

logger = logging.getLogger(__name__)


def sync_feed_to_github(github_token: str, repo_name: str, feed_content: str, file_path: str = "feed.xml"):
    if not github_token or "YOUR_" in github_token:
        logger.warning("[GITHUB] Token is not configured. Skipping feed synchronization.")
        return

    logger.info(f"[GITHUB] Synchronizing {file_path} to repository {repo_name}...")
    try:
        g = Github(github_token)
        repo = g.get_repo(repo_name)

        commit_message = f"Automated Prom.ua feed update: {file_path}"

        try:
            contents = repo.get_contents(file_path)
            repo.update_file(
                contents.path,
                commit_message,
                feed_content,
                contents.sha,
            )
            logger.info(f"[GITHUB] File '{file_path}' was updated.")

        except GithubException as e:
            if e.status == 404:
                repo.create_file(
                    file_path,
                    commit_message,
                    feed_content,
                )
                logger.info(f"[GITHUB] File '{file_path}' was created.")
            elif e.status == 401:
                logger.error("[GITHUB] Authorization failed. Check the GitHub token.")
            else:
                logger.error(f"[GITHUB] GitHub API request failed: {e}")

    except Exception as e:
        logger.error(f"[GITHUB] Critical GitHub synchronization error: {e}")
