import re
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from .github_client import GitHubClient
from .models import (
    AnalyzeResponse,
    ErrorResponse,
    RepoStats,
    RateLimitInfo,
)


router = APIRouter()


def parse_github_url(url: str) -> tuple[str, str]:
    """
    Parse GitHub URL to extract owner and repo.
    
    Supported formats:
    - https://github.com/owner/repo
    - github.com/owner/repo
    - owner/repo
    
    Returns:
        tuple of (owner, repo)
    
    Raises:
        ValueError: If URL is invalid
    """
    # Remove trailing slashes and whitespace
    url = url.strip().rstrip("/")
    
    # If just owner/repo format
    if "/" in url and not url.startswith("http"):
        parts = url.split("/")
        if len(parts) == 2:
            return parts[0], parts[1]
    
    # Try to extract from full URL
    patterns = [
        r"github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$",
        r"github\.com/([^/]+)/([^/]+)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            owner, repo = match.groups()
            # Remove .git suffix if present
            repo = repo.replace(".git", "")
            return owner, repo
    
    raise ValueError("Invalid GitHub URL format")


def calculate_stats(issues: list[dict]) -> RepoStats:
    """Calculate repository statistics from issues."""
    total = len(issues)
    open_count = sum(1 for i in issues if i.state == "open")
    closed_count = total - open_count
    
    with_prs = sum(1 for i in issues if i.linked_prs)
    without_prs = total - with_prs
    
    return RepoStats(
        total_issues=total,
        open_issues=open_count,
        closed_issues=closed_count,
        issues_with_prs=with_prs,
        issues_without_prs=without_prs,
    )


@router.get("/api/analyze", response_model=AnalyzeResponse)
async def analyze_repo(
    repo: str = Query(..., description="GitHub repository URL or owner/repo"),
    token: Optional[str] = Query(None, description="GitHub personal access token"),
):
    """
    Analyze a GitHub repository to find issues and their linked PRs.
    
    Returns all issues with their associated pull requests, along with
    statistics about the repository.
    """
    try:
        owner, repo_name = parse_github_url(repo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Initialize GitHub client
    client = GitHubClient(token=token)
    
    try:
        # Validate repository exists
        client.validate_repo(owner, repo_name)
    except Exception as e:
        if "404" in str(e):
            raise HTTPException(
                status_code=404,
                detail=f"Repository '{owner}/{repo_name}' not found or is private"
            )
        raise HTTPException(status_code=500, detail=f"Error validating repository: {str(e)}")
    
    try:
        # Fetch issues and PRs
        issues = client.get_issues(owner, repo_name)
        prs = client.get_pull_requests(owner, repo_name)
        
        # Link PRs to issues
        issues_with_prs = client.link_prs_to_issues(issues, prs, owner, repo_name)
        
        # Get rate limit info
        rate_limit_data = client.get_rate_limit()
        rate_limit = RateLimitInfo(
            remaining=rate_limit_data["remaining"],
            limit=rate_limit_data["limit"],
            reset_time=rate_limit_data.get("reset_time")
        )
        
        # Calculate stats
        stats = calculate_stats(issues_with_prs)
        
        return AnalyzeResponse(
            owner=owner,
            repo=repo_name,
            issues=issues_with_prs,
            stats=stats,
            rate_limit=rate_limit
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching repository data: {str(e)}"
        )


@router.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
