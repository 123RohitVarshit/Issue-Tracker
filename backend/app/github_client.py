import httpx
import os
from typing import Optional
from .models import IssueModel, PRModel, LabelModel, IssueWithPRs, LinkedPR


class GitHubClient:
    """
    Client for interacting with GitHub REST API.
    
    Handles fetching issues, pull requests, and linking PRs to issues.
    """
    
    BASE_URL = "https://api.github.com"
    
    def __init__(self, token: Optional[str] = None):
        """
        Initialize GitHub client.
        
        Args:
            token: Optional GitHub personal access token for higher rate limits
        """
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
    
    def _make_request(self, url: str, **kwargs) -> dict | list:
        """Make HTTP request to GitHub API."""
        with httpx.Client(headers=self.headers, timeout=30.0) as client:
            response = client.get(url, **kwargs)
            response.raise_for_status()
            return response.json()
    
    def _get_all_pages(self, url: str, **kwargs) -> list:
        """Fetch all pages of a GitHub API endpoint."""
        results = []
        page = 1
        
        while page <= 10:
            params = {"per_page": 100, "page": page, **kwargs}
            data = self._make_request(url, params=params)
            
            if not data:
                break
                
            results.extend(data)
            
            if len(data) < 100:
                break
                
            page += 1
        
        return results
    
    def get_rate_limit(self) -> dict:
        """Get current rate limit status."""
        data = self._make_request(f"{self.BASE_URL}/rate_limit")
        core = data.get("resources", {}).get("core", {})
        return {
            "remaining": core.get("remaining", 0),
            "limit": core.get("limit", 60),
            "reset_time": None
        }
    
    def validate_repo(self, owner: str, repo: str) -> dict:
        """Validate that repository exists and is accessible."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}"
        return self._make_request(url)
    
    def get_issues(self, owner: str, repo: str) -> list[IssueModel]:
        """
        Fetch all issues for a repository.
        
        Excludes pull requests (they're handled separately).
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/issues"
        params = {"state": "all", "sort": "created", "direction": "desc"}
        
        all_issues = self._get_all_pages(url, **params)
        
        # Filter out pull requests (they have 'pull_request' key)
        issues = [item for item in all_issues if "pull_request" not in item]
        
        return [
            IssueModel(
                number=issue["number"],
                title=issue["title"],
                state=issue["state"],
                body=issue.get("body"),
                labels=[
                    LabelModel(name=label["name"], color=label["color"])
                    for label in issue.get("labels", [])
                ],
                created_at=issue["created_at"],
                closed_at=issue.get("closed_at"),
                html_url=issue["html_url"]
            )
            for issue in issues
        ]
    
    def get_pull_requests(self, owner: str, repo: str) -> list[PRModel]:
        """Fetch all pull requests for a repository."""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/pulls"
        params = {"state": "all", "sort": "created", "direction": "desc"}
        
        all_prs = self._get_all_pages(url, **params)
        
        return [
            PRModel(
                number=pr["number"],
                title=pr["title"],
                state=pr["state"],
                merged=pr.get("merged", False),
                merged_at=pr.get("merged_at"),
                closed_at=pr.get("closed_at"),
                created_at=pr["created_at"],
                html_url=pr["html_url"],
                body=pr.get("body")
            )
            for pr in all_prs
        ]
    
    def link_prs_to_issues(
        self, issues: list[IssueModel], prs: list[PRModel], owner: str, repo: str
    ) -> list[IssueWithPRs]:
        """
        Link pull requests to issues by checking PR descriptions.
        
        A PR is linked to an issue if the PR body mentions the issue number
        (e.g., "Fixes #123", "Closes #123", "References #123").
        """
        # Create lookup dict for PRs by number
        pr_lookup = {pr.number: pr for pr in prs}
        
        # Build a mapping of issue numbers to PRs that reference them
        issue_to_prs = {}
        
        for pr in prs:
            if not pr.body:
                continue
            
            # Look for issue references in PR body
            # Matches: #123, fixes #123, closes #123, references #123, etc.
            import re
            issue_refs = re.findall(r'(?:fixes|closes|references|resolves|about)\s*#(\d+)', pr.body.lower())
            
            for issue_num_str in issue_refs:
                try:
                    issue_num = int(issue_num_str)
                    if issue_num not in issue_to_prs:
                        issue_to_prs[issue_num] = []
                    issue_to_prs[issue_num].append(pr)
                except ValueError:
                    pass
        
        result = []
        
        for issue in issues:
            # Get linked PRs for this issue
            linked_pr_list = issue_to_prs.get(issue.number, [])
            
            linked_prs = []
            for pr in linked_pr_list:
                # Generate summary from PR body
                summary = ""
                if pr.body:
                    # Get first 150 chars, clean up whitespace
                    summary = " ".join(pr.body.split())[:150]
                
                linked_prs.append(
                    LinkedPR(
                        number=pr.number,
                        title=pr.title,
                        state=pr.state,
                        merged=pr.merged,
                        html_url=pr.html_url,
                        summary=summary
                    )
                )
            
            result.append(
                IssueWithPRs(
                    number=issue.number,
                    title=issue.title,
                    state=issue.state,
                    body=issue.body,
                    labels=issue.labels,
                    created_at=issue.created_at,
                    closed_at=issue.closed_at,
                    html_url=issue.html_url,
                    linked_prs=linked_prs
                )
            )
        
        return result
